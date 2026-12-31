"""Tags the player's longest thinks as #slow-S?, where S is the seconds spent."""
from analyses.zeitnot import is_zeitnot
from common import add_tag, clock_before, copy_game, player_moves, time_control

# Lower these limits to get more moves to review.
SLOW_SECONDS = 18
SLOW_SECONDS_WITH_INCREMENT = 22
# With little time left, a shorter think is slow too.
LOW_CLOCK_SECONDS = 30
LOW_CLOCK_SLOW_SECONDS = 10
MAX_PER_GAME = 3


def analyze(game, ctx):
    game = copy_game(game)
    slow_moves = [node for node in player_moves(game, ctx.player) if is_slow(node)]
    slow_moves.sort(key=seconds_spent, reverse=True)
    for node in slow_moves[:MAX_PER_GAME]:
        add_tag(node, f"#slow-{int(seconds_spent(node) + 0.5)}?")
    return game


def is_slow(node):
    seconds = seconds_spent(node)
    if seconds is None or is_zeitnot(node):
        return False
    return seconds >= slow_limit(node)


def slow_limit(node):
    """Return the seconds that make a move slow, given the time left and the time control."""
    if clock_before(node) is not None and clock_before(node) < LOW_CLOCK_SECONDS:
        return LOW_CLOCK_SLOW_SECONDS
    _, increment = time_control(node.game())
    return SLOW_SECONDS_WITH_INCREMENT if increment else SLOW_SECONDS


def seconds_spent(node):
    """Return the seconds spent on a move, or None."""
    if node.emt() is not None:
        return node.emt()
    before, after = clock_before(node), node.clock()
    if before is None or after is None:
        return None
    _, increment = time_control(node.game())
    return round(before - after + increment, 3)
