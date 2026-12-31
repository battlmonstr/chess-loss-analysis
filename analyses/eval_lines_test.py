import chess
import pytest
from chess.engine import Cp

import analyses.eval_lines
from common import best_line, fish_moves, get_tags, pass_move
from testing import FakeEngine, analyze, read_pgn

AFTER_E5 = "rnbqkbnr/pppp1ppp/8/4p3/4P3/8/PPPP1PPP/RNBQKBNR w KQkq - 0 2"
AFTER_NF3 = "rnbqkbnr/pppp1ppp/8/4p3/4P3/5N2/PPPP1PPP/RNBQKB1R b KQkq - 1 2"


def run(moves, engine=None, tag="#mistake", **kwargs):
    return analyze(analyses.eval_lines, read_pgn(moves, **kwargs), engine or FakeEngine(), tag)


def sans(nodes):
    return [node.san() for node in nodes]


def test_adds_the_best_lines_before_and_after_the_move():
    before = [(Cp(50), "Nf3 Nc6 Bb5"), (Cp(40), "Nc3 Nf6"), (Cp(30), "d4 exd4")]
    game = run("1. e4 e5 2. a3 { #mistake? [%eval -1.5] } Nc6", FakeEngine({AFTER_E5: before}))
    e4, e5, a3, nc6 = game.mainline()
    assert sans(fish_moves(e5)) == ["Nf3", "Nc3", "d4"]
    assert [n.eval().white().score() for n in fish_moves(e5)] == [50, 40, 30]
    assert [get_tags(n) for n in fish_moves(e5)] == [["#fish-1"], ["#fish-2"], ["#fish-3"]]
    assert sans(best_line(e5)) == ["Nf3", "Nc6", "Bb5"]
    assert sans(fish_moves(e5)[1].mainline()) == []
    assert len(fish_moves(a3)) == 3
    assert fish_moves(e4) == [] and fish_moves(nc6) == []
    assert a3.comment == "#mistake? [%eval -1.5]"


def test_replaces_the_line_from_eval():
    game = run("1. e4 e5 2. a3 { #mistake? } (2. d4) (2. h3 { #fish-1 [%eval 0.1] } a6 { #fish-1 }) 2... Nc6",
               FakeEngine({AFTER_E5: [(Cp(50), "Nf3 Nc6"), (Cp(40), "Nc3"), (Cp(30), "d4")]}))
    e5 = game.next().next()
    assert sans(e5.variations)[:2] == ["a3", "d4"]
    assert sans(fish_moves(e5)) == ["Nf3", "Nc3", "d4"]


def test_adds_evals_along_the_best_line():
    engine = FakeEngine({
        AFTER_E5: [(Cp(50), "Nf3 Nc6 Bb5"), (Cp(40), "Nc3"), (Cp(30), "d4")],
        AFTER_NF3: [(Cp(20), "Nf6"), (Cp(25), "Nc6"), (Cp(30), "d6")],
    })
    nf3 = best_line(run("1. e4 e5 2. a3 { #mistake? } Nc6", engine).next().next())[0]
    # The line itself stays first, the other moves are numbered after it.
    assert [(n.san(), get_tags(n)[0], n.eval().white().score()) for n in fish_moves(nf3)] \
        == [("Nc6", "#fish-1", 25), ("Nf6", "#fish-2", 20), ("d6", "#fish-3", 30)]


def test_evaluates_ten_steps():
    line = best_line(run("1. e4 e5 2. a3 { #mistake? } Nc6").next().next())
    assert len(line) == 12
    assert [len(fish_moves(step)) for step in line] == [3] * 10 + [1, 0]


def test_passes():
    game = run("1. e4 e5 2. a3 { #mistake? } Nc6")
    e4, e5, a3, nc6 = game.mainline()
    # instead of the move, and after the best moves
    for node in (e5, best_line(e5)[0], best_line(a3)[0]):
        assert pass_move(node).eval() is not None
        assert len(best_line(pass_move(node))) == 4
    assert pass_move(a3) is None


def test_no_pass_in_check():
    game = run("1. e4 f5 2. a3 g5 3. Qh5#", tag="#slow")
    assert str(game) == str(read_pgn("1. e4 f5 2. a3 g5 3. Qh5#"))
    game = run("1. e4 e5 2. Bc4 a6 3. Bxf7+ Kxf7 { #slow-30 }", white="opponent", black="me", tag="#slow")
    in_check = game.end().parent
    assert in_check.board().is_check()
    assert pass_move(in_check) is None and best_line(in_check)


def test_nothing_after_mate():
    game = run("1. e4 f5 2. a3 g5 3. Qh5# { #slow-30 }", tag="#slow")
    assert best_line(game.end()) == []
    assert best_line(game.end().parent)


def test_line_that_ends_in_mate():
    engine = FakeEngine({
        "rnbqkbnr/ppppp2p/8/5pp1/4P3/P7/1PPP1PPP/RNBQKBNR w KQkq - 0 3": [
            (chess.engine.Mate(1), "Qh5#"), (Cp(50), "exf5"), (Cp(40), "d4")],
    })
    game = run("1. e4 f5 2. a3 g5 3. d4 { #mistake? }", engine)
    mate, = best_line(game.end().parent)
    assert mate.board().is_checkmate() and mate.variations == []


def test_last_move_of_the_game():
    game = run("1. e4 e5 2. a3 { #mistake? }")
    assert sans(game.mainline()) == ["e4", "e5", "a3"]
    assert len(best_line(game.end())) == 12
    assert len(fish_moves(game.end())) == 3


def test_single_legal_move():
    fen = "k7/8/8/8/8/7r/r7/6K1 w - - 0 1"
    game = run("1. Kf1 { #mistake? } Rh1#", fen=fen)
    assert len(fish_moves(game)) == 1


@pytest.mark.parametrize("comment", ["#slow-30 #mistake?", "#slow-30 #strategy"])
def test_a_move_with_two_tags_is_done_once(comment):
    game = run(f"1. e4 e5 2. a3 {{ {comment} }} Nc6", tag="#slow")
    engine = FakeEngine()
    run_again = analyze(analyses.eval_lines, game, engine, "#mistake")
    assert engine.calls == 0 and str(run_again) == str(game)


def test_only_the_players_moves():
    pgn = "1. e4 { #strategy } e5 { #mistake? }"
    assert str(run(pgn)) == str(read_pgn(pgn))
