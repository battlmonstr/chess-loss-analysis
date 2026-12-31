"""Replaces the tags of a mistake with #repeat? when the same opportunity was available a few moves before."""
import re

from common import best_line, copy_game, get_tags, has_tag, player_moves, replace_tag

MAX_MOVES_APART = 3


def analyze(game, ctx):
    game = copy_game(game)
    repeats = []
    last, last_i = None, 0
    for i, node in enumerate(player_moves(game, ctx.player)):
        if not mistake_tags(node):
            continue
        if last is not None and i - last_i <= MAX_MOVES_APART:
            repeats.append((node, repeated_tags(last, node)))
        last, last_i = node, i

    # Change the tags at the end, because finding repeats needs the tags of the previous mistake.
    for node, repeated in repeats:
        mark_repeat(node, repeated)
    return game


def mark_repeat(node, repeated):
    if not repeated or has_tag(node, "#repeat"):
        return
    # #repeat is about the whole move, so it is not added if there is something new about this mistake.
    is_whole_move = repeated == mistake_tags(node)
    for i, tag in enumerate(repeated):
        replace_tag(node, tag, ["#repeat?"] if is_whole_move and i == 0 else [])


def mistake_tags(node):
    """Return the tags written by mistake_classify. Tags confirmed by the player don't count."""
    tags = get_tags(node)
    guesses = r"#(mistake|strategy|tactic(-\d+)?)\?"
    # The tags of a mate have no "?".
    pattern = guesses + r"|#tactic-\d+|#mate" if "#mate" in tags else guesses
    return [tag for tag in tags if re.fullmatch(pattern, tag)]


def repeated_tags(previous, node):
    """Return the mistake tags of a move that are about the same opportunity as the previous mistake."""
    is_missed_repeat = same_best_move(previous.parent, node.parent)
    is_allowed_repeat = any(is_allowed(tag) for tag in mistake_tags(previous)) and same_best_move(previous, node)
    repeated = []
    is_repeat = False
    for tag in mistake_tags(node):
        # A mate goes with the tactic before it.
        if tag != "#mate":
            is_repeat = is_allowed_repeat if is_allowed(tag) else is_missed_repeat
        if is_repeat:
            repeated.append(tag)
    return repeated


def is_allowed(tag):
    """Tell if a tag is an allowed tactic: it has an even number of half-moves."""
    match = re.match(r"#tactic-(\d+)", tag)
    return match is not None and int(match.group(1)) % 2 == 0


def same_best_move(a, b):
    line_a, line_b = best_line(a), best_line(b)
    return bool(line_a and line_b) and line_a[0].move == line_b[0].move
