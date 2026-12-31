"""Tags the first position where the player had a winning endgame in zeitnot, and didn't win the game."""
import chess

from analyses.zeitnot import is_zeitnot
from common import add_tag, copy_game, eval_change, player_color, player_moves

ENDGAME_PIECES = 5
WINNABLE = 500  # centipawns
# From here on it is easy, or there is a mate: missing it is a tactic mistake.
TOO_EASY = 1000


def analyze(game, ctx):
    game = copy_game(game)
    if player_outcome(game, ctx.player) not in ("loss", "draw"):
        return game
    for node in player_moves(game, ctx.player):
        if is_zeitnot(node) and is_endgame(node.parent.board()) and is_winnable(node):
            for tag in ("#zeitnot", "#endgame", "#winnable"):
                add_tag(node, tag)
            break
    return game


def is_endgame(board):
    pieces = board.occupied & ~board.kings & ~board.pawns
    return chess.popcount(pieces) <= ENDGAME_PIECES


def is_winnable(node):
    before, _ = eval_change(node)
    return WINNABLE <= before < TOO_EASY


def player_outcome(game, player):
    """Return "win", "loss" or "draw", or None for an unfinished game."""
    color = player_color(game, player)
    winners = {"1-0": chess.WHITE, "0-1": chess.BLACK, "1/2-1/2": None}
    result = game.headers.get("Result")
    if result not in winners:
        return None
    if winners[result] is None:
        return "draw"
    return "win" if winners[result] == color else "loss"
