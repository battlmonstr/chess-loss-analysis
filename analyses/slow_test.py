import pytest

import analyses.slow
from testing import analyze, read_pgn, tags_by_move


def tags(moves, **kwargs):
    return tags_by_move(analyze(analyses.slow, read_pgn(moves, **kwargs)))


def game(*clocks):
    """Return moves with the given clocks of white."""
    sans = ["Nf3", "Ng1"]
    replies = ["Nf6", "Ng8"]
    return " ".join(f"{i + 1}. {sans[i % 2]} {{ [%clk {clk(c)}] }} {replies[i % 2]} {{ [%clk 0:03:00] }}"
                    for i, c in enumerate(clocks))


def clk(seconds):
    return f"0:{int(seconds // 60):02}:{seconds % 60:04.1f}"


def test_threshold_and_increment():
    assert tags(game(180, 160)) == {"2. Ng1": ["#slow-22?"]}
    assert tags(game(180, 160.1)) == {}


def test_threshold_without_increment():
    assert tags(game(180, 162), time_control="180") == {"2. Ng1": ["#slow-18?"]}
    assert tags(game(180, 162.1), time_control="180") == {}


def test_rounds_to_the_nearest_second():
    assert tags(game(180, 157.5)) == {"2. Ng1": ["#slow-25?"]}
    assert tags(game(180, 157.6)) == {"2. Ng1": ["#slow-24?"]}


def test_first_move():
    assert tags(game(150)) == {"1. Nf3": ["#slow-32?"]}
    assert tags(game(150), time_control="-") == {}


def test_black():
    moves = "1. e4 { [%clk 0:02:00] } e5 { [%clk 0:02:30] }"
    assert tags(moves, white="opponent", black="me") == {"1... e5": ["#slow-32?"]}


@pytest.mark.parametrize("before, after, expected", [
    (29.9, 21.9, ["#slow-10?"]),
    (29.9, 22, None),
    (30, 21, None),
    (20, 12, ["#slow-10?"]),
    (19.9, 1, None),  # zeitnot
])
def test_low_clock(before, after, expected):
    # The clock comes down in steps that are too slow to matter: only the last move is checked.
    assert tags(game(180, before, after)).get("3. Nf3") == expected


def test_low_clock_without_increment():
    assert tags(game(180, 29, 19), time_control="180")["3. Nf3"] == ["#slow-10?"]
    assert "3. Nf3" not in tags(game(180, 30, 15), time_control="180")


def test_keeps_the_longest_three():
    assert tags(game(155, 126, 101, 76, 48)) == {
        "2. Ng1": ["#slow-31?"],
        "1. Nf3": ["#slow-27?"],
        "5. Nf3": ["#slow-30?"],
    }


def test_no_clocks():
    assert tags("1. e4 e5 2. Nf3 Nc6") == {}


def test_elapsed_time():
    assert tags("1. e4 { [%emt 0:00:40] }") == {"1. e4": ["#slow-40?"]}
