import pytest

import analyses.mistake_repeat_filter
from common import get_tags
from testing import analyze, read_pgn, tags_by_move

# White moves back and forth. {n} is the comment of white's n-th move, and {bn} the best line instead of it.
WHITE = """1. Na3 {{ {0} }} (1. {b0} {{ #fish-1 }}) 1... Na6 (1... {r0} {{ #fish-1 }})
    2. Nb1 {{ {1} }} (2. {b1} {{ #fish-1 }}) 2... Nb8 (2... {r1} {{ #fish-1 }})
    3. Na3 {{ {2} }} (3. {b2} {{ #fish-1 }}) 3... Na6 (3... {r2} {{ #fish-1 }})
    4. Nb1 {{ {3} }} (4. {b3} {{ #fish-1 }}) 4... Nb8 (4... {r3} {{ #fish-1 }})
    5. Na3 {{ {4} }} (5. {b4} {{ #fish-1 }}) 5... Na6 (5... {r4} {{ #fish-1 }})"""


def comments(*tags, best=("e4",) * 5, replies=("e5",) * 5):
    """Return the comments of white's moves after the filter."""
    names = {f"b{i}": san for i, san in enumerate(best)}
    names.update({f"r{i}": san for i, san in enumerate(replies)})
    game = read_pgn(WHITE.format(*tags, *[""] * (5 - len(tags)), **names))
    game = analyze(analyses.mistake_repeat_filter, game)
    return [node.comment for node in game.mainline() if node.parent.turn()]


OTHER_REPLIES = ("e5", "d5", "c5", "g5", "f5")
OTHER_BEST = ("e4", "d4", "c4", "g4", "f4")


@pytest.mark.parametrize("tag", ["#mistake?", "#strategy?", "#tactic?", "#tactic-3?", "#tactic-3 #mate"])
def test_missed_repeat(tag):
    assert comments(tag, tag, replies=OTHER_REPLIES)[:2] == [tag, "#repeat?"]


def test_allowed_repeat():
    assert comments("#tactic-2?", "#tactic-2?", best=OTHER_BEST)[:2] == ["#tactic-2?", "#repeat?"]


def test_allowed_with_another_refutation():
    # The best moves are the same, but they don't matter here.
    assert comments("#tactic-2?", "#tactic-2?", replies=OTHER_REPLIES)[:2] == ["#tactic-2?"] * 2


def test_allowed_after_missed():
    assert comments("#tactic-3?", "#tactic-2?")[:2] == ["#tactic-3?", "#tactic-2?"]


def test_another_best_move():
    assert comments("#mistake?", "#mistake?", best=OTHER_BEST)[:2] == ["#mistake?"] * 2


def test_three_in_a_row():
    assert comments("#mistake? note [%eval 1.0]", "#strategy?", "#tactic-3?")[:3] \
        == ["#mistake? note [%eval 1.0]", "#repeat?", "#repeat?"]


def test_keeps_what_is_new():
    # The same miss again, but this time it also allows a tactic.
    assert comments("#tactic-3?", "#tactic-3? #tactic-2?", replies=OTHER_REPLIES)[:2] == ["#tactic-3?", "#tactic-2?"]
    assert comments("#tactic-2?", "#tactic-3? #tactic-2 #mate", best=OTHER_BEST)[:2] == ["#tactic-2?", "#tactic-3?"]


def test_moves_apart():
    assert comments("#mistake?", "", "", "#mistake?")[3] == "#repeat?"
    assert comments("#mistake?", "", "", "", "#mistake?")[4] == "#mistake?"
    # Measured from the last repeat.
    assert comments("#mistake?", "", "#mistake?", "", "#mistake?") \
        == ["#mistake?", "", "#repeat?", "", "#repeat?"]


def test_keeps_the_rest_of_the_comment():
    assert comments("#mistake?", "#slow-30 #mistake? #quiet? my note [%clk 0:01:00]")[1] \
        == "#slow-30 #repeat? #quiet? my note [%clk 0:01:00]"


@pytest.mark.parametrize("tag", ["#mistake", "#strategy", "#tactic-3"])
def test_ignores_confirmed_tags(tag):
    assert comments(tag, tag)[:2] == [tag, tag]


@pytest.mark.parametrize("tag", ["#repeat", "#repeat?"])
def test_keeps_an_existing_repeat(tag):
    assert comments("#mistake?", f"#mistake? {tag}")[1] == f"#mistake? {tag}"


def test_ignores_moves_without_lines():
    game = analyze(analyses.mistake_repeat_filter,
                   read_pgn("1. e4 { #mistake? } e5 2. Nf3 { #mistake? } Nc6"))
    assert tags_by_move(game) == {"1. e4": ["#mistake?"], "2. Nf3": ["#mistake?"]}
    assert get_tags(game) == []
