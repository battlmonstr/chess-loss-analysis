"""Tags the player's big eval drops as #mistake?."""
from analyses.zeitnot import is_zeitnot
from common import add_tag, copy_game, eval_change, has_tag, player_moves

MIN_DROP = 100  # centipawns

MISTAKE_TAGS = ("#mistake", "#tactic", "#strategy", "#repeat")


def analyze(game, ctx):
    game = copy_game(game)
    for node in player_moves(game, ctx.player):
        before, after = eval_change(node)
        if before - after < MIN_DROP or is_zeitnot(node):
            continue
        if not any(has_tag(node, name) for name in MISTAKE_TAGS):
            add_tag(node, "#mistake?")
    return game
