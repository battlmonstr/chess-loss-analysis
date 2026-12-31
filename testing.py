"""Shared helpers for tests."""
import io

import chess
import chess.engine
import chess.pgn

from common import Context, get_tags

PLAYER = "me"


def read_pgn(moves, white=PLAYER, black="opponent", result="0-1", time_control="180+2", fen=None):
    headers = {"White": white, "Black": black, "Result": result, "TimeControl": time_control}
    if fen:
        headers.update({"SetUp": "1", "FEN": fen})
    text = "".join(f'[{name} "{value}"]\n' for name, value in headers.items() if value is not None)
    game = chess.pgn.read_game(io.StringIO(f"{text}\n{moves} {result}\n"))
    assert not game.errors, game.errors
    return game


def analyze(module, game, engine=None, tag=None):
    """Run an analysis, and check what must hold for all of them."""
    ctx = Context(PLAYER, engine, tag)
    before = str(game)
    result = module.analyze(game, ctx)
    assert str(game) == before, "the input was changed"
    assert str(read_back(result)) == str(result), "the output does not survive saving"
    calls = engine.calls if engine else 0
    assert str(module.analyze(result, ctx)) == str(result), "a second run changed the output"
    assert not engine or engine.calls == calls, "a second run asked the engine"
    return result


def read_back(game):
    return chess.pgn.read_game(io.StringIO(str(game)))


def tags_by_move(game):
    """Return {"3... Nf6": ["#tag"]} for the moves of the game that have tags."""
    result = {}
    for node in game.mainline():
        if get_tags(node):
            dots = "." if node.parent.turn() == chess.WHITE else "..."
            result[f"{node.parent.board().fullmove_number}{dots} {node.san()}"] = get_tags(node)
    return result


class FakeEngine:
    """Returns the lines given for a position, or its first legal moves with an even eval."""

    def __init__(self, lines=None):
        # {fen: [(score for white, "san san san")]}
        self.lines = {fen_key(fen): lines for fen, lines in (lines or {}).items()}
        self.calls = 0
        self.boards = []

    def analyse(self, board, limit, multipv=1, game=None):
        self.calls += 1
        self.boards.append(board.copy())
        assert board.is_valid() and not board.is_game_over()
        lines = self.lines.get(fen_key(board.fen()))
        if lines is None:
            infos = [(chess.engine.Cp(0), first_moves(board, move)) for move in sorted_moves(board)[:multipv]]
        else:
            infos = [(score, parse_line(board, line)) for score, line in lines]
        return [{"score": chess.engine.PovScore(score, chess.WHITE), "pv": pv} for score, pv in infos[:multipv]]


def fen_key(fen):
    """Return a FEN without the move counters and the en passant square."""
    return " ".join(fen.split()[:3])


def sorted_moves(board):
    return sorted(board.legal_moves, key=lambda move: move.uci())


def first_moves(board, move, count=12):
    board = board.copy()
    moves = []
    while move is not None and len(moves) < count:
        moves.append(move)
        board.push(move)
        move = next(iter(sorted_moves(board)), None)
    return moves


def parse_line(board, line):
    board = board.copy()
    return [board.push_san(san) for san in line.split()]
