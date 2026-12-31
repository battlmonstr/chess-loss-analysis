import pytest

import analyses.mistake_decided_filter
from testing import analyze, read_pgn


def comment(tags, before, after, color="white"):
    """Return what is left of a comment, with the evals before and after the move from the player's side."""
    if color == "white":
        game = read_pgn(f"1. e4 {{ [%eval 0] }} e5 {{ [%eval {before}] }} 2. Nf3 {{ {tags} [%eval {after}] }}")
    else:
        game = read_pgn(f"1. e4 {{ [%eval {-before}] }} e5 {{ {tags} [%eval {-after}] }}", white="opponent", black="me")
    end = analyze(analyses.mistake_decided_filter, game).end()
    return end.comment[:end.comment.index("[%eval")].strip()


@pytest.mark.parametrize("color", ["white", "black"])
@pytest.mark.parametrize("before, after, is_removed", [
    (12, 7, True),
    (12, 6.99, False),
    (-7, -10, True),
    (-6.99, -10, False),
    (9, -9, False),
])
def test_decided(color, before, after, is_removed):
    for tag in ("#mistake?", "#strategy?"):
        assert comment(tag, before, after, color) == ("" if is_removed else tag)


@pytest.mark.parametrize("tags", ["#tactic?", "#tactic-3?", "#tactic-3 #mate", "#mistake", "#strategy"])
def test_keeps_tactics_and_confirmed_tags(tags):
    assert comment(tags, 12, 8) == tags


def test_keeps_the_rest_of_the_comment():
    assert comment("#slow-30 #mistake? #quiet? my note", 12, 8) == "#slow-30 #quiet? my note"
