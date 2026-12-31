import chess
import pytest
from chess.engine import Cp, Mate

import analyses.eval_lines
import analyses.mistake_classify
from common import best_line, get_tags
from testing import FakeEngine, analyze, read_pgn

# White can take a knight.
KNIGHT = "4k3/8/8/3n4/8/8/8/3RK3 w - - 0 1"
# Nothing to win.
ROOKS = "r3k3/8/8/8/8/8/8/R3K3 w - - 0 1"
ROOKS_AFTER = "r3k3/8/8/8/8/8/8/1R2K3 b - - 1 1"


def classify(moves, fen, lines, **kwargs):
    """Prepare the engine lines, and classify the only mistake. Return its position."""
    game = analyze(analyses.eval_lines, read_pgn(moves, fen=fen, **kwargs), FakeEngine(lines), "#mistake")
    game = analyze(analyses.mistake_classify, game)
    return next(node for node in game.mainline() if get_tags(node))


def tags(*args, **kwargs):
    return get_tags(classify(*args, **kwargs))


def equal(*moves):
    return [(Cp(0), move) for move in moves]


def test_missed_material():
    lines = {KNIGHT: [(Cp(500), "Rxd5 Ke7"), (Cp(0), "Kf1"), (Cp(0), "Kf2")]}
    assert tags("1. Ke2 { #mistake? } Nf6", KNIGHT, lines) == ["#tactic-1?"]


def test_allowed_material():
    # The rook goes where the knight can take it.
    after = "4k3/8/8/3n4/8/4R3/8/4K3 b - - 1 1"
    lines = {
        "4k3/8/8/3n4/8/R7/8/4K3 w - - 0 1": equal("Ra4", "Ra5", "Ra6"),
        after: [(Cp(-300), "Nxe3 Ke2"), (Cp(0), "Kd7"), (Cp(0), "Kd8")],
    }
    assert tags("1. Re3+ { #mistake? } Nxe3", "4k3/8/8/3n4/8/R7/8/4K3 w - - 0 1", lines) == ["#tactic-2?"]


def test_black():
    fen = "3rk3/8/8/3N4/8/8/8/4K3 b - - 0 1"
    lines = {fen: [(Cp(-500), "Rxd5 Ke2"), (Cp(0), "Kd7"), (Cp(0), "Kf7")]}
    assert tags("1... Kf8 { #mistake? } 2. Nf4", fen, lines, white="opponent", black="me") == ["#tactic-1?"]


def test_missed_and_allowed():
    # White doesn't take the knight, and it takes the rook.
    lines = {
        KNIGHT: [(Cp(500), "Rxd5 Ke7"), (Cp(0), "Kf1"), (Cp(0), "Kf2")],
        "4k3/8/8/3n4/8/3R4/8/4K3 b - - 1 1": [(Cp(-300), "Nf4 Kd2 Nxd3 Kxd3"), (Cp(0), "Ke7"), (Cp(0), "Kf7")],
        "4k3/8/8/8/5n2/3R4/8/4K3 w - - 2 2": [(Cp(-300), "Kd2"), (Cp(-400), "Kd1"), (Cp(-500), "Kf1")],
        "4k3/8/8/8/5n2/3R4/3K4/8 b - - 3 2": [(Cp(-300), "Nxd3"), (Cp(0), "Ke7"), (Cp(0), "Kf7")],
    }
    assert tags("1. Rd3 { #mistake? } Nf4", KNIGHT, lines) == ["#tactic-1?", "#tactic-4?"]


def test_an_even_trade_is_not_a_tactic():
    fen = "3rk3/8/8/3r4/8/8/3R4/3RK3 w - - 0 1"
    lines = {
        fen: equal("Rxd5 Rxd5 Rxd5", "Rc2", "Rb2"),
        "3rk3/8/8/3R4/8/8/8/3RK3 b - - 0 1": equal("Rxd5", "Ke7", "Kf7"),
        "4k3/8/8/3r4/8/8/8/3RK3 w - - 0 2": equal("Rc1", "Rb1", "Ra1"),
    }
    assert "#tactic-1?" not in tags("1. Ra2 { #mistake? } Ra8", fen, lines)


def test_missed_mate():
    fen = "6k1/5ppp/8/8/8/8/8/R5K1 w - - 0 1"
    lines = {fen: [(Mate(1), "Ra8#"), (Cp(500), "Ra7"), (Cp(500), "Ra6")]}
    assert tags("1. Kf2 { #mistake? } h6", fen, lines) == ["#tactic-1", "#mate"]


def test_allowed_mate():
    lines = {
        "r5k1/8/8/8/8/8/5PPP/3R2K1 w - - 0 1": equal("h3", "g3", "f3"),
        "r5k1/8/8/8/3R4/8/5PPP/6K1 b - - 1 1": [(Mate(-1), "Ra1+ Rd1 Rxd1#"), (Cp(0), "Ra7"), (Cp(0), "Ra6")],
    }
    assert tags("1. Rd4 { #mistake? } Rb8", "r5k1/8/8/8/8/8/5PPP/3R2K1 w - - 0 1", lines) == ["#tactic-2", "#mate"]


@pytest.mark.parametrize("moves, expected", [(4, ["#tactic-7", "#mate"]), (5, ["#tactic?"])])
def test_only_short_mates_count(moves, expected):
    lines = {ROOKS: [(Mate(moves), "Kf2 Kf7"), (Cp(0), "Kd2"), (Cp(0), "Ke2")], ROOKS_AFTER: equal("Kd7", "Ke7", "Kf7")}
    assert tags("1. Rb1 { #mistake? } Kf7", ROOKS, lines) == expected


def test_a_mate_that_stays_a_mate_is_not_missed():
    lines = {
        ROOKS: [(Mate(2), "Kf2 Kf7"), (Mate(3), "Kd2"), (Mate(3), "Ke2")],
        ROOKS_AFTER: [(Mate(4), "Kd7"), (Mate(4), "Ke7"), (Mate(4), "Kf7")],
    }
    assert tags("1. Rb1 { #mistake? } Kf7", ROOKS, lines) == ["#strategy?"]


@pytest.mark.parametrize("gap, expected", [
    (150, "#tactic?"),
    (149, "#mistake?"),
    (100, "#mistake?"),
    (99, "#strategy?"),
])
def test_the_gap_to_the_second_best_move(gap, expected):
    before = {ROOKS: [(Cp(gap), "Kf2 Kf7"), (Cp(0), "Kd2"), (Cp(0), "Ke2")], ROOKS_AFTER: equal("Kd7", "Ke7", "Kf7")}
    assert tags("1. Rb1 { #mistake? } Kf7", ROOKS, before) == [expected]
    after = {ROOKS: equal("Kf2", "Kd2", "Ke2"), ROOKS_AFTER: [(Cp(-gap), "Kd7 Kf2"), (Cp(0), "Ke7"), (Cp(0), "Kf7")]}
    assert tags("1. Rb1 { #mistake? } Kf7", ROOKS, after) == [expected]


@pytest.mark.parametrize("waiting_moves, expected", [(3, ["#tactic-7?"]), (4, ["#strategy?"])])
def test_a_tactic_is_settled_within_eight_plies(waiting_moves, expected):
    # The kings walk before the knight is taken. No position is quiet until then.
    walk = ["Kf2 Kf7", "Kg2 Kg7", "Kh2 Kh7", "Kh3 Kh6"]
    line = " ".join(walk[:waiting_moves] + ["Rxd5", "Kg6", "Kg3"])
    board = chess.Board(KNIGHT)
    lines = {KNIGHT: [(Cp(90), line), (Cp(0), "Kd2"), (Cp(0), "Rd2")]}
    for san in line.split()[:-3]:
        board.push_san(san)
        sign = 1 if board.turn else -1
        others = [move for move in board.legal_moves if board.san(move) not in line.split()]
        lines[board.fen()] = [(Cp(sign * (90 - 45 * i)), board.san(move)) for i, move in enumerate(others[:3])]
    assert tags("1. Rc1 { #mistake? } Kf7", KNIGHT, lines) == expected


def test_threat():
    # After Rxd5 the winner would play Rd7 if the opponent passed.
    lines = {
        KNIGHT: [(Cp(500), "Rxd5 Ke7"), (Cp(0), "Kf1"), (Cp(0), "Kf2")],
        "4k3/8/8/3R4/8/8/8/4K3 w - - 1 2": [(Cp(500), "Rd7")],
    }
    node = classify("1. Ke2 { #mistake? } Nf6", KNIGHT, lines)
    best = best_line(node.parent)[0]
    assert [arrow.pgn() for arrow in best.arrows()] == ["Rd5d7"]
    assert get_tags(best) == ["#fish-1"]
    assert node.arrows() == []

    # Classifying the same mistake again doesn't add the arrow twice.
    node.comment = "#mistake?"
    game = analyze(analyses.mistake_classify, node.game())
    assert [arrow.pgn() for arrow in best_line(game)[0].arrows()] == ["Rd5d7"]


@pytest.mark.parametrize("comment", ["#mistake", "#strategy", "#tactic-3 my note"])
def test_keeps_confirmed_tags(comment):
    game = read_pgn(f"1. Ke2 {{ {comment} }} Nf6", fen=KNIGHT)
    assert str(analyze(analyses.mistake_classify, game)) == str(game)


def test_stalemate_has_no_allowed_side():
    fen = "7k/8/8/8/8/8/6Q1/K7 w - - 0 1"
    lines = {fen: [(Cp(900), "Qf3 Kg7"), (Cp(900), "Qe4"), (Cp(900), "Qd5")]}
    assert tags("1. Qg6 { #mistake? }", fen, lines) == ["#strategy?"]


def test_missing_lines():
    with pytest.raises(ValueError, match="no engine lines for 1. Ke2"):
        analyze(analyses.mistake_classify, read_pgn("1. Ke2 { #mistake? } Nf6", fen=KNIGHT))
