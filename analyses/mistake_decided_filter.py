"""Removes mistakes made when the game was already decided, unless they are tactics."""
from common import copy_game, eval_change, get_tags, player_moves, replace_tag

DECIDED = 700  # centipawns


def analyze(game, ctx):
    game = copy_game(game)
    for node in player_moves(game, ctx.player):
        tags = [tag for tag in get_tags(node) if tag in ("#mistake?", "#strategy?")]
        if tags and is_decided(node):
            for tag in tags:
                replace_tag(node, tag, [])
    return game


def is_decided(node):
    """Tell if the player was still winning after the move, or already losing before it."""
    before, after = eval_change(node)
    return after >= DECIDED or before <= -DECIDED
