"""Replaces #mistake? with a more specific tag, using the engine lines from eval_lines.

Each rule looks at two sides: what the player missed (the lines before the move),
and what the player allowed (the lines after it).
"""
from typing import List, NamedTuple

import chess
import chess.pgn
import chess.svg

from common import MATE_SCORE, best_line, copy_game, fish_moves, get_tags, move_name, mover, pass_move, player_moves, \
    replace_tag

MAX_MATE_MOVES = 4
MAX_TACTIC_PLIES = 8
# How far to look for a quiet position. It confirms that a gain lasts.
QUIET_PLIES = 10
# All in centipawns.
QUIET_SPREAD = 40
TACTIC_GAP = 150
STRATEGY_GAP = 100
# Evals above this are equally winning.
MAX_EVAL = 1500

PIECE_VALUES = {chess.PAWN: 1, chess.KNIGHT: 3, chess.BISHOP: 3, chess.ROOK: 5, chess.QUEEN: 9, chess.KING: 0}


class Side(NamedTuple):
    """The best line for the side that wins something."""
    winner: chess.Color
    # The position where the line starts.
    start: chess.pgn.GameNode
    # The first move of the engine line.
    best: chess.pgn.GameNode
    # Positions after 0, 1, 2... half-moves, counted from the position before the player's move.
    positions: List[chess.pgn.GameNode]
    # Material won by the winner in each position.
    gains: List[int]


def analyze(game, ctx):
    game = copy_game(game)
    for node in player_moves(game, ctx.player):
        if "#mistake?" in get_tags(node):
            classify(node)
    return game


def classify(node):
    missed = missed_side(node)
    allowed = allowed_side(node)
    sides = [side for side in (missed, allowed) if side is not None]

    tags = []
    for side in sides:
        side_tags = mate_tags(side, missed, allowed) or material_tags(side)
        if side_tags:
            tags += side_tags
            add_threat(side)
    if not tags and has_only_move(sides, TACTIC_GAP):
        tags = ["#tactic?"]
        for side in sides:
            if best_move_gap(side.start) >= TACTIC_GAP:
                add_threat(side)
    if not tags and is_strategy(sides):
        tags = ["#strategy?"]
    if tags:
        replace_tag(node, "#mistake?", tags)


# Rules

def mate_tags(side, missed, allowed):
    """A short mate that is new: a mate that stays a mate after the move is not a mistake."""
    moves = mate_in(side, side.winner)
    if not 0 < moves <= MAX_MATE_MOVES:
        return []
    other = allowed if side is missed else missed
    if other is not None and mate_in(other, side.winner) > 0:
        return []
    plies = moves * 2 - 1 if side is missed else moves * 2
    return [f"#tactic-{plies}", "#mate"]


def material_tags(side):
    """Material is won by the first quiet position of the line."""
    quiet = next((i for i in range(1, len(side.positions)) if i <= QUIET_PLIES and is_quiet(side.positions[i])), None)
    if quiet is None or side.gains[quiet] < 1:
        return []
    # The gain is settled when it stays until the quiet position.
    plies = quiet
    while side.gains[plies - 1] >= 1:
        plies -= 1
    return [f"#tactic-{plies}?"] if plies <= MAX_TACTIC_PLIES else []


def has_only_move(sides, gap):
    return any(best_move_gap(side.start) >= gap for side in sides)


def is_strategy(sides):
    return not has_only_move(sides, STRATEGY_GAP) and not any(has_lasting_gain(side) for side in sides)


# Engine lines

def missed_side(node):
    line = checked_line(node.parent, node)
    return make_side(mover(node), node.parent, node.parent, [node.parent, *line])


def allowed_side(node):
    if node.board().is_game_over():
        return None
    line = checked_line(node, node)
    return make_side(not mover(node), node, node.parent, [node.parent, node, *line])


def checked_line(position, node):
    line = best_line(position)
    if not line or len(position_evals(position)) < min(2, position.board().legal_moves.count()):
        raise ValueError(f"no engine lines for {move_name(node)}")
    return line


def make_side(winner, start, before, positions):
    balances = [material(position.board(), winner) for position in positions]
    line_start = 1 if start is before else 2
    return Side(winner, start, positions[line_start], positions, [balance - balances[0] for balance in balances])


def material(board, color):
    return sum(PIECE_VALUES[piece.piece_type] * (1 if piece.color == color else -1)
               for piece in board.piece_map().values())


def mate_in(side, color):
    """Return in how many moves the color mates in the best line, negative if it gets mated, or 0."""
    return side.best.eval().pov(color).mate() or 0


def position_evals(node):
    """Return [(eval, move)] of the best moves at a position from the side to move, best first."""
    evals = [(n.eval().pov(node.turn()).score(mate_score=MATE_SCORE), n)
             for n in fish_moves(node) if n.eval() is not None]
    evals.sort(key=lambda pair: pair[0], reverse=True)
    return [(max(-MAX_EVAL, min(MAX_EVAL, value)), n) for value, n in evals]


def best_move_gap(node):
    """Return how much better the best move is than the second best, or 0 for a forced move."""
    evals = position_evals(node)
    return evals[0][0] - evals[1][0] if len(evals) > 1 else 0


def is_quiet(node):
    """The top moves are about equal, nobody is in check, and the best move is not a capture."""
    board = node.board()
    if board.is_game_over():
        return True
    evals = position_evals(node)
    if board.is_check() or len(evals) < 2:
        return False
    return evals[0][0] - evals[-1][0] <= QUIET_SPREAD and not board.is_capture(evals[0][1].move)


def has_lasting_gain(side):
    """Tell if material is won within a few plies, and stays won for two more."""
    return any(len(side.gains) > i + 1 and min(side.gains[i:i + 3]) >= 1 for i in range(1, MAX_TACTIC_PLIES + 1))


# Threat

def add_threat(side):
    """Draw what the winner would play next if the other side passed after the best move."""
    passed = pass_move(side.best)
    threat = best_line(passed) if passed is not None else []
    if threat:
        move = threat[0].move
        threat_arrow = chess.svg.Arrow(move.from_square, move.to_square, color="red")
        # Arrows can't be compared directly.
        other_arrows = [arrow for arrow in side.best.arrows() if arrow.pgn() != threat_arrow.pgn()]
        side.best.set_arrows([*other_arrows, threat_arrow])
