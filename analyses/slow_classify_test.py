import pytest

import analyses.slow_classify
from common import get_tags
from testing import analyze, read_pgn

GAME = """1. e4 e5 2. Nf3 {{ {tags} }} (2. d4 {{ #fish-1 [%eval {best}] }})
    (2. -- {{ #fish-1 [%eval {passed}] }} 2... d5 {{ #fish-1 }}) 2... Nc6"""


def tags(best, passed, tags="#slow-30"):
    game = analyze(analyses.slow_classify, read_pgn(GAME.format(tags=tags, best=best, passed=passed)))
    return get_tags(game.next().next().next())


@pytest.mark.parametrize("best, passed, expected", [
    (0.3, 0.2, "#quiet?"),
    (0.3, -1.49, "#quiet?"),
    (0.3, -1.5, "#calc?"),
    (0.3, "#-3", "#calc?"),
    ("#2", 9.0, "#calc?"),
    ("#2", "#4", "#quiet?"),
])
def test_cost_of_passing(best, passed, expected):
    assert tags(best, passed) == ["#slow-30", expected]


def test_black():
    game = read_pgn("""1. e4 e5 { #slow-30 } (1... c5 { #fish-1 [%eval 0.3] }) (1... -- { #fish-1 [%eval 2.1] })""",
                    white="opponent", black="me")
    assert get_tags(analyze(analyses.slow_classify, game).end()) == ["#slow-30", "#calc?"]


def test_check():
    game = read_pgn("1. e4 f5 2. a3 a6 3. Qh5+ g6 { #slow-30 }", white="opponent", black="me")
    assert get_tags(analyze(analyses.slow_classify, game).end()) == ["#slow-30", "#calc?"]


def test_goes_next_to_the_slow_tag():
    assert tags(0.3, 0.2, "#slow-30? text") == ["#slow-30?", "#quiet?"]
    assert tags(0.3, 0.2, "#slow-30 #tactic-3? text") == ["#slow-30", "#quiet?", "#tactic-3?"]


@pytest.mark.parametrize("reason", ["#quiet", "#quiet?", "#calc", "#calc?"])
def test_keeps_an_existing_reason(reason):
    assert tags(0.3, -5, f"#slow-30 {reason}") == ["#slow-30", reason]


def test_missing_lines():
    with pytest.raises(ValueError, match="no engine lines for 1. e4"):
        analyze(analyses.slow_classify, read_pgn("1. e4 { #slow-30 }"))
