"""Defines zeitnot. A helper for other analyses."""
from common import clock_before

ZEITNOT_SECONDS = 20


def is_zeitnot(node):
    """Tell if the player was in zeitnot before making this move."""
    clock = clock_before(node)
    return clock is not None and clock < ZEITNOT_SECONDS
