import pytest

import analyses.mistake
from testing import analyze, read_pgn, tags_by_move


def tags(moves, **kwargs):
    return tags_by_move(analyze(analyses.mistake, read_pgn(moves, **kwargs)))


BLACK = dict(white="opponent", black="me")


def test_tags_only_the_players_drops():
    moves = "1. e4 { [%eval 0.3] } f6 { [%eval 2.0] } 2. g4 { [%eval -1.0] } a6 { [%eval 1.0] } 3. a3 { [%eval 0.9] }"
    assert tags(moves) == {"2. g4": ["#mistake?"]}
    assert tags(moves, **BLACK) == {"1... f6": ["#mistake?"], "2... a6": ["#mistake?"]}


def test_threshold():
    assert tags("1. g4 { [%eval -0.99] }") == {}
    assert tags("1. g4 { [%eval -1.0] }") == {"1. g4": ["#mistake?"]}
    assert tags("1. e4 { [%eval 0.35] } e5 { [%eval 0.35] } 2. g4 { [%eval -0.65] }") == {"2. g4": ["#mistake?"]}


def test_mates():
    assert tags("1. e4 { [%eval 0] } e5 { [%eval #3] } 2. a3 { [%eval 20.0] }") == {"2. a3": ["#mistake?"]}
    assert tags("1. e4 { [%eval 0] } e5 { [%eval #3] } 2. a3 { [%eval #5] }") == {}
    assert tags("1. e4 { [%eval 0] } e5 { [%eval 0] } 2. a3 { [%eval #-9] }") == {"2. a3": ["#mistake?"]}


def test_stalemate_is_a_mistake():
    fen = "7k/8/8/8/8/8/6Q1/K7 b - - 0 1"
    assert tags("1... Kh7 { [%eval 9.0] } 2. Qg1 { [%eval 9.0] } Kh8 { [%eval 9.0] } 3. Qg6", fen=fen) \
        == {"3. Qg6": ["#mistake?"]}


def test_giving_mate_is_not_a_mistake():
    moves = "1. f3 { [%eval 0] } e5 { [%eval 0] } 2. g4 { [%eval #-1] } Qh4#"
    assert tags(moves, **BLACK) == {}


def test_skips_zeitnot():
    moves = "1. e4 { [%eval 0] [%clk 0:00:%s] } e5 { [%eval 0] } 2. g4 { [%eval -3] }"
    assert tags(moves.replace("%s", "19")) == {}
    assert tags(moves.replace("%s", "20")) == {"2. g4": ["#mistake?"]}


@pytest.mark.parametrize("tag", ["#mistake", "#tactic-4", "#strategy?", "#repeat?"])
def test_keeps_existing_mistake_tags(tag):
    assert tags("1. g4 { %s [%%eval -3] }" % tag) == {"1. g4": [tag]}


def test_missing_eval():
    with pytest.raises(ValueError, match=r"no eval after 1\.\.\. e5"):
        tags("1. e4 { [%eval 0] } e5 2. g4 { [%eval -3] }")
