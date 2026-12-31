from chess.engine import Cp

import analyses.eval
from common import best_line, get_tags
from testing import FakeEngine, analyze, read_pgn

START = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"
AFTER_E4 = "rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR b KQkq - 0 1"
AFTER_E5 = "rnbqkbnr/pppp1ppp/8/4p3/4P3/8/PPPP1PPP/RNBQKBNR w KQkq - 0 2"


def test_adds_evals_and_lines():
    engine = FakeEngine({AFTER_E4: [(Cp(30), "c5 Nf3 d6")], AFTER_E5: [(Cp(40), "Nf3 Nc6")]})
    game = analyze(analyses.eval, read_pgn("1. e4 { note [%clk 0:02:59] } e5 (1... e6)"), engine)
    e4, e5 = game.mainline()
    assert e4.comment == "note [%clk 0:02:59] [%eval 0.30,18]"
    assert [n.san() for n in best_line(e4)] == ["c5", "Nf3", "d6"]
    assert all(get_tags(n) == ["#fish-1"] for n in best_line(e4))
    assert e4.variations[1].san() == "e6"
    assert e5.eval_depth() == 18
    assert [n.san() for n in best_line(e5)] == ["Nf3", "Nc6"]
    assert engine.calls == 2


def test_replaces_an_eval_without_a_line():
    engine = FakeEngine({AFTER_E4: [(Cp(30), "c5")]})
    game = analyze(analyses.eval, read_pgn("1. e4 { [%eval 0.9] }"), engine)
    assert game.next().comment == "[%eval 0.30,18]"


def test_best_line_can_start_with_the_played_move():
    engine = FakeEngine({AFTER_E4: [(Cp(30), "e5 Nf3")], AFTER_E5: [(Cp(40), "Nc3")]})
    game = analyze(analyses.eval, read_pgn("1. e4 e5"), engine)
    e4, e5 = game.mainline()
    assert [n.san() for n in best_line(e4)] == ["e5", "Nf3"]
    assert [n.san() for n in best_line(e5)] == ["Nc3"]


def test_nothing_after_mate():
    engine = FakeEngine()
    game = analyze(analyses.eval, read_pgn("1. f3 e5 2. g4 Qh4#"), engine)
    assert game.end().eval() is None and best_line(game.end()) == []
    assert engine.calls == 3
