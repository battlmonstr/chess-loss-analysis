import chess
import pytest

import analyses.zeitnot_winnable
from testing import analyze, read_pgn, tags_by_move

TAGS = ["#zeitnot", "#endgame", "#winnable"]
# 5 pieces
ENDGAME = "r3k3/pp6/8/8/8/8/PP6/RQR1K2B w - - 0 1"
MOVES = """1. Kf1 {{ [%clk 0:00:{clock}] [%eval 9] }} Kd7 {{ [%clk 0:01:00] [%eval {before}] }}
    2. Kg1 {{ [%clk 0:00:09] [%eval 9] }} Ke7 {{ [%clk 0:01:00] [%eval 9] }} 3. Kf1 {{ [%clk 0:00:08] [%eval 9] }}"""


def tagged(clock=19, before=5.0, fen=ENDGAME, **kwargs):
    game = read_pgn(MOVES.format(clock=clock, before=before), fen=fen, **{"result": "0-1", **kwargs})
    return tags_by_move(analyze(analyses.zeitnot_winnable, game))


@pytest.mark.parametrize("result", ["0-1", "1/2-1/2"])
def test_tags_only_the_first_move(result):
    assert tagged(result=result) == {"2. Kg1": TAGS}


@pytest.mark.parametrize("before", ["#6", 10.0])
def test_too_easy(before):
    assert tagged(before=before) == {"3. Kf1": TAGS}


def test_just_hard_enough():
    assert tagged(before=9.99) == {"2. Kg1": TAGS}


@pytest.mark.parametrize("result", ["1-0", "*"])
def test_won_or_unfinished_game(result):
    assert tagged(result=result) == {}


def test_not_in_zeitnot_yet():
    assert tagged(clock=20) == {"3. Kf1": TAGS}


def test_not_winning_enough():
    assert tagged(before=4.99) == {"3. Kf1": TAGS}


def test_too_many_pieces():
    assert tagged(fen=ENDGAME.replace("PP6/R", "PPN5/R")) == {}


def test_black():
    game = read_pgn("1. Kf1 { [%eval -6] } Kd7 { [%clk 0:00:08] [%eval -6] }", white="opponent", black="me",
                    result="1-0", time_control="15+0", fen=ENDGAME)
    assert tags_by_move(analyze(analyses.zeitnot_winnable, game)) == {"1... Kd7": TAGS}


def test_endgame():
    is_endgame = analyses.zeitnot_winnable.is_endgame
    assert is_endgame(chess.Board(ENDGAME))
    assert not is_endgame(chess.Board())
