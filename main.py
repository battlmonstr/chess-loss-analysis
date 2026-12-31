import argparse
import concurrent.futures
import contextlib
import datetime
import sys
import threading
import time

import chess.engine
import chess.pgn

import analyses.eval
import analyses.eval_lines
import analyses.mistake
import analyses.mistake_classify
import analyses.mistake_decided_filter
import analyses.mistake_repeat_filter
import analyses.orientation
import analyses.remove_lines
import analyses.slow
import analyses.slow_classify
import analyses.zeitnot_winnable
from common import Context

ENGINE = "stockfish"
ENGINE_OPTIONS = {"Threads": 1, "Hash": 128}  # hash in MB


def eval_lines(tag):
    return lambda game, ctx: analyses.eval_lines.analyze(game, ctx._replace(tag=tag))


EVAL_MISTAKES = [
    analyses.eval.analyze,
    analyses.mistake.analyze,
    analyses.slow.analyze,
    eval_lines("#mistake"),
    eval_lines("#slow"),
]

ANNOTATE_EVALED = [
    analyses.orientation.analyze,
    analyses.mistake_classify.analyze,
    analyses.mistake_decided_filter.analyze,
    analyses.mistake_repeat_filter.analyze,
    analyses.slow_classify.analyze,
    analyses.zeitnot_winnable.analyze,
]

# name: (functions, needs the engine, help)
COMMANDS = {
    "annotate": (EVAL_MISTAKES + ANNOTATE_EVALED, True, "eval_mistakes, then annotate_evaled"),
    "eval_mistakes": (EVAL_MISTAKES, True, "add evals and engine lines, and tag mistakes and slow moves"),
    "annotate_evaled": (ANNOTATE_EVALED, False, "classify the mistakes and slow moves, without the engine"),
    "orientation": ([analyses.orientation.analyze], False, "show the games you played as black from your side"),
    "remove_lines": ([analyses.remove_lines.analyze], False, "remove the side lines with a tag, for example #fish"),
}


class GameError(Exception):
    pass


def detect_hero(games):
    """Detect the player name by finding a name that appears in both of the first 2 games."""
    if len(games) < 2:
        return None
    players_0 = set([games[0].headers.get("White"), games[0].headers.get("Black")])
    players_1 = set([games[1].headers.get("White"), games[1].headers.get("Black")])
    common = players_0.intersection(players_1)
    if len(common) == 1:
        return common.pop()
    return None


def read_games(pgn_path):
    games = []
    with open(pgn_path, encoding="utf-8") as f:
        while True:
            game = chess.pgn.read_game(f)
            if game is None:
                return games
            games.append(game)
            if game.errors:
                raise GameError(f"{game_name(len(games), game)}: {game.errors[0]}")


def open_output(path):
    return open(path, "w", encoding="utf-8") if path else contextlib.nullcontext(sys.stdout)


def write_games(f, games):
    for game in games:
        print(game, file=f, end="\n\n")


def game_name(number, game):
    return f"game {number} ({game.headers.get('White')} - {game.headers.get('Black')})"


class Engines:
    """Gives every thread its own engine."""

    def __init__(self):
        self.local = threading.local()
        self.all = []

    def get(self):
        if not hasattr(self.local, "engine"):
            self.local.engine = chess.engine.SimpleEngine.popen_uci(ENGINE)
            self.all.append(self.local.engine)
            self.local.engine.configure(ENGINE_OPTIONS)
        return self.local.engine

    def close(self):
        for engine in self.all:
            engine.close()


def run(functions, game, ctx):
    for function in functions:
        game = function(game, ctx)
    return game


def progress(done, total, seconds):
    """Return the progress and the time left, assuming the other games take as long as the finished ones."""
    left = datetime.timedelta(seconds=round(seconds / done * (total - done)))
    return f"{done} of {total}, {left} left"


def run_all(functions, games, player, workers, engines, tag=None, skip=0):
    """Return the resulting games in the input order, without the first ones if skip is given."""
    def run_one(number, game):
        try:
            return run(functions, game, Context(player, engines.get() if engines else None, tag))
        except ValueError as e:
            raise GameError(f"{game_name(number, game)}: {e}") from e

    start = time.monotonic()
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as executor:
        futures = [executor.submit(run_one, i + 1, game) for i, game in enumerate(games) if i >= skip]
        try:
            for i, future in enumerate(concurrent.futures.as_completed(futures)):
                future.result()  # raises the error of a failed game
                print(progress(i + 1, len(futures), time.monotonic() - start), file=sys.stderr)
            return [future.result() for future in futures]
        except BaseException:
            # Don't wait for the games that are still running.
            for future in futures:
                future.cancel()
            if engines:
                engines.close()
            raise


def parse_args(args=None):
    parser = argparse.ArgumentParser(description="ETUDE: Errors Tagged, Understood, Drilled, Eliminated")
    subparsers = parser.add_subparsers(dest="command", required=True, metavar="COMMAND")
    for name, (_, _, help_text) in COMMANDS.items():
        subparser = subparsers.add_parser(name, help=help_text, description=help_text)
        if name == "remove_lines":
            subparser.add_argument("tag", type=lambda tag: "#" + tag.lstrip("#"),
                                   help="fish or '#fish' for all engine lines, fish-2 for only those")
        subparser.add_argument("pgn", help="path to the input .pgn file")
        subparser.add_argument("-o", "--output", help="path to the output .pgn file (default: stdout)")
        subparser.add_argument("--player",
                               help="your name in the games (default: the name in both of the first 2 games)")
        subparser.add_argument("--skip", type=int, default=0, metavar="N",
                               help="leave the first N games out of the output")
        subparser.add_argument("--workers", type=int, default=4, help="number of games processed at once (default: 4)")
    return parser.parse_args(args)


def main():
    args = parse_args()
    functions, needs_engine, _ = COMMANDS[args.command]
    engines = Engines() if needs_engine else None
    try:
        games = read_games(args.pgn)
        player = args.player or detect_hero(games)
        if player is None and args.command != "remove_lines":
            raise GameError("could not detect the player name, please specify --player")
        results = run_all(functions, games, player, args.workers, engines, getattr(args, "tag", None),
                          args.skip)
        with open_output(args.output) as output:
            write_games(output, results)
    except (GameError, OSError, chess.engine.EngineError) as e:
        sys.exit(f"error: {e}")
    finally:
        if engines:
            engines.close()


if __name__ == "__main__":
    main()
