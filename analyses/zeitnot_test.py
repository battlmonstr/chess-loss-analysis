from analyses.zeitnot import is_zeitnot
from testing import read_pgn


def zeitnot_moves(moves, **kwargs):
    return [node.san() for node in read_pgn(moves, **kwargs).mainline() if is_zeitnot(node)]


def test_is_zeitnot_looks_at_the_clock_before_the_move():
    moves = "1. e4 { [%clk 0:00:20] } e5 { [%clk 0:00:19.9] } 2. Nf3 { [%clk 0:00:05] } Nc6 { [%clk 0:01:00] } 3. d4 d6"
    assert zeitnot_moves(moves) == ["Nc6", "d4"]


def test_first_move_starts_with_the_base_time():
    assert zeitnot_moves("1. e4 e5", time_control="15+0") == ["e4", "e5"]
    assert zeitnot_moves("1. e4 e5", time_control="180+2") == []


def test_no_clocks():
    assert zeitnot_moves("1. e4 e5 2. Nf3 Nc6", time_control="-") == []
