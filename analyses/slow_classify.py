"""Adds the likely reason of a long think: #quiet? if nothing was urgent, or #calc?."""
from common import best_line, centipawns, copy_game, get_tags, has_tag, move_name, mover, pass_move, player_moves, \
    replace_tag, tag_name

URGENT_PASS_COST = 180  # centipawns


def analyze(game, ctx):
    game = copy_game(game)
    for node in player_moves(game, ctx.player):
        if has_tag(node, "#quiet") or has_tag(node, "#calc"):
            continue
        for tag in get_tags(node):
            if tag_name(tag) == "#slow":
                replace_tag(node, tag, [tag, "#calc?" if is_urgent(node) else "#quiet?"])
    return game


def is_urgent(node):
    """Tell if passing instead of this move would cost a lot."""
    position, color = node.parent, mover(node)
    if position.board().is_check():
        return True
    line, passed = best_line(position), pass_move(position)
    if not line or passed is None:
        raise ValueError(f"no engine lines for {move_name(node)}")
    return centipawns(line[0], color) - centipawns(passed, color) >= URGENT_PASS_COST
