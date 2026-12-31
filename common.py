import re
from typing import NamedTuple, Optional

import chess
import chess.engine
import chess.pgn

# A forced mate counts as 100 pawns.
MATE_SCORE = 10000

ENGINE_DEPTH = 18

TAG_REGEX = re.compile(r"(?<![^\s\]])#[a-z]+(?:-[a-z0-9]+)?\??(?![^\s\[])")


class Context(NamedTuple):
    """What a game can't tell. Passed next to a game, never attached to it."""
    player: str
    engine: Optional[chess.engine.SimpleEngine] = None
    tag: Optional[str] = None


# Games

def copy_game(game):
    return game.accept(chess.pgn.GameBuilder())


def player_color(game, player):
    for color, header in ((chess.WHITE, "White"), (chess.BLACK, "Black")):
        if game.headers.get(header) == player:
            return color
    raise ValueError(f"{player} is not a player of this game")


def player_moves(game, player):
    """Return the player's moves, without variations."""
    color = player_color(game, player)
    return [node for node in game.mainline() if mover(node) == color]


def mover(node):
    """Return the color that made this move."""
    return node.parent.turn()


def move_name(node):
    """Return a move like "24... c5"."""
    dots = "." if mover(node) == chess.WHITE else "..."
    return f"{node.parent.board().fullmove_number}{dots} {node.san()}"


# Tags

def get_tags(node):
    return TAG_REGEX.findall(node.comment)


def tag_name(tag):
    """Return a tag without its value and "?": "#tactic" for "#tactic-3?"."""
    return tag.rstrip("?").split("-")[0]


def has_tag(node, name):
    """Tell if a move has a tag with this name: "#tactic" matches "#tactic-3?"."""
    return any(tag_name(tag) == name for tag in get_tags(node))


def add_tag(node, tag):
    """Add a tag after the other tags, or at the start of the comment."""
    if tag in get_tags(node):
        return
    insert_text(node, tag)


def insert_text(node, text):
    """Insert text after the last tag, or at the start of the comment."""
    end = max((match.end() for match in TAG_REGEX.finditer(node.comment)), default=0)
    parts = [node.comment[:end], text, node.comment[end:].lstrip()]
    node.comment = " ".join(part for part in parts if part)


def replace_tag(node, tag, new_tags):
    """Replace a tag with other tags. No new tags means remove it."""
    for match in TAG_REGEX.finditer(node.comment):
        if match.group() == tag:
            before, after = node.comment[:match.start()], node.comment[match.end():]
            parts = [before.rstrip(), *new_tags, after.lstrip()]
            node.comment = " ".join(part for part in parts if part)
            return


# Clock

def time_control(game):
    """Return (base_seconds, increment_seconds) from the TimeControl header, or (None, 0)."""
    base, _, increment = game.headers.get("TimeControl", "").partition("+")
    try:
        return float(base), float(increment or 0)
    except ValueError:
        return None, 0


def clock_before(node):
    """Return the seconds the player had before making this move, or None."""
    previous = node.parent.parent
    if previous is None or previous.parent is None:
        return time_control(node.game())[0]
    return previous.clock()


# Evals, in centipawns

def centipawns(node, color):
    """Return the eval after a move from the color's side, or None if it's missing."""
    if node.eval() is not None:
        return node.eval().pov(color).score(mate_score=MATE_SCORE)
    if node.parent is None:
        return 0
    board = node.board()
    if board.is_checkmate():
        return MATE_SCORE if board.turn != color else -MATE_SCORE
    if board.is_game_over():
        return 0
    return None


def eval_change(node):
    """Return the evals before and after a move from the mover's side."""
    color = mover(node)
    evals = []
    for position in (node.parent, node):
        value = centipawns(position, color)
        if value is None:
            raise ValueError(f"no eval after {move_name(position)}")
        evals.append(value)
    return evals


# Engine lines: variations where every move is tagged #fish-N

def ask_engine(engine, board, count=1, depth=ENGINE_DEPTH):
    """Return the best lines as [(score, moves)], best first.

    A new "game" clears the hash, so the same position always gets the same answer.
    """
    infos = engine.analyse(board, chess.engine.Limit(depth=depth), multipv=count, game=object())
    return [(info["score"], info["pv"]) for info in infos if info.get("pv")]


def add_line(node, moves, tag, score=None):
    """Add an engine line as a variation, with the eval on its first move. Return that move."""
    first = None
    for move in moves:
        node = node.add_variation(move, comment=tag)
        if first is None:
            first = node
            if score is not None:
                first.set_eval(score)
    return first


def lines_node(node, create=False):
    """Return the node whose variations are the engine lines of the position after a move.

    A line after the last move would look like a part of the game,
    so there the lines are in a variation that repeats the last move.
    """
    if not node.is_end() or node.parent is None or is_fish(node):
        return node
    for sibling in node.parent.variations:
        if sibling.move == node.move and any(is_fish(n) for n in sibling.variations):
            if not is_fish(sibling):
                return sibling
    return node.parent.add_variation(node.move) if create else node


def is_fish(node):
    return has_tag(node, "#fish")


def fish_moves(node):
    """Return the first moves of the engine lines at a position, except after a pass."""
    return [n for n in lines_node(node).variations if is_fish(n) and n.move]


def best_line(node):
    """Return the moves of the best engine line at a position."""
    line = []
    while True:
        node = next((n for n in fish_moves(node) if "#fish-1" in get_tags(n)), None)
        if node is None:
            return line
        line.append(node)


def pass_move(node):
    """Return the pass at a position, or None. An engine line follows it."""
    return next((n for n in lines_node(node).variations if is_fish(n) and not n.move), None)
