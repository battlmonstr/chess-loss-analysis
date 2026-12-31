import analyses.orientation
from testing import analyze, read_pgn

MOVES = "1. e4 { #slow-30? my note [%clk 0:02:30] } (1. d4 d5) 1... e5"


def test_black():
    game = read_pgn(MOVES, white="opponent", black="me")
    result = analyze(analyses.orientation, game)
    assert result.headers["Orientation"] == "black"
    # The rest stays the same.
    del result.headers["Orientation"]
    assert str(result) == str(game)


def test_white():
    game = read_pgn(MOVES)
    assert str(analyze(analyses.orientation, game)) == str(game)
