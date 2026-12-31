"""Removes the side lines with a given tag, for example the engine lines tagged #fish-N.

Your own moves stay, also when they continue a tagged line.
"""
from common import copy_game, get_tags, tag_name


def analyze(game, ctx):
    game = copy_game(game)
    for node in [game, *game.mainline()]:
        for variation in node.variations[1:]:
            remove_lines(variation, ctx.tag)
    return game


def remove_lines(node, tag):
    """Remove the tagged moves of a side line from its end, up to the first move that must stay."""
    had_variations = bool(node.variations)
    for variation in list(node.variations):
        remove_lines(variation, tag)
    if node.variations:
        return
    if is_tagged(node, tag) or (had_variations and is_repeated_move(node)):
        node.parent.remove_variation(node)


def is_tagged(node, tag):
    """Tell if a move has a tag: "#fish" matches every "#fish-N", but "#fish-2" matches only itself."""
    return any(tag in (found, tag_name(found)) for found in get_tags(node))


def is_repeated_move(node):
    """Tell if this is the copy of the last move that holds the engine lines after it (see lines_node)."""
    first = node.parent.variations[0]
    return not node.comment and first is not node and first.move == node.move
