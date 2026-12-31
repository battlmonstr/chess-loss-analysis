"""Puts the player at the bottom of the board: adds [Orientation "black"] to the games played as black.

Without this header the editors show white at the bottom.
"""
import chess

from common import copy_game, player_color


def analyze(game, ctx):
    game = copy_game(game)
    if player_color(game, ctx.player) == chess.BLACK:
        game.headers["Orientation"] = "black"
    return game
