import chess
import pytest

from common import add_tag, best_line, centipawns, clock_before, copy_game, eval_change, fish_moves, get_tags, \
    has_tag, lines_node, move_name, pass_move, player_color, player_moves, replace_tag, time_control
from testing import read_pgn


def comment_node(comment):
    node = chess.pgn.Game().add_variation(chess.Move.from_uci("e2e4"))
    node.comment = comment
    return node


def test_copy_game_is_independent():
    game = read_pgn("1. e4 { note } e5 (1... c5 { [%eval 0.3] }) 2. Nf3")
    copy = copy_game(game)
    assert str(copy) == str(game)
    copy.next().comment = "changed"
    assert game.next().comment == "note"


def test_player_moves():
    moves = "1. e4 e5 (1... c5 2. c3) 2. Nf3 Nc6"
    assert [n.san() for n in player_moves(read_pgn(moves), "me")] == ["e4", "Nf3"]
    game = read_pgn(moves, white="opponent", black="me")
    assert player_color(game, "me") == chess.BLACK
    assert [move_name(n) for n in player_moves(game, "me")] == ["1... e5", "2... Nc6"]


def test_unknown_player():
    with pytest.raises(ValueError, match="stranger"):
        player_moves(read_pgn("1. e4"), "stranger")


@pytest.mark.parametrize("comment, tags", [
    ("", []),
    ("#mistake?", ["#mistake?"]),
    ("#tactic-6? #mate text [%eval #3,16]", ["#tactic-6?", "#mate"]),
    ("[%eval 1.0] [%cal Re2e4]#slow-30 #fork-n?", ["#slow-30", "#fork-n?"]),
    ("move #1 and a#b", []),
])
def test_get_tags(comment, tags):
    assert get_tags(comment_node(comment)) == tags


def test_has_tag():
    node = comment_node("#tactic-6? #slow-30")
    assert has_tag(node, "#tactic") and has_tag(node, "#slow")
    assert not has_tag(node, "#tact") and not has_tag(node, "#mate")


@pytest.mark.parametrize("comment, expected", [
    ("", "#new"),
    ("text [%eval 1.0]", "#new text [%eval 1.0]"),
    ("#old text", "#old #new text"),
    ("[%clk 0:01:00] #old text", "[%clk 0:01:00] #old #new text"),
    ("#new text", "#new text"),
])
def test_add_tag(comment, expected):
    node = comment_node(comment)
    add_tag(node, "#new")
    assert node.comment == expected


@pytest.mark.parametrize("comment, new_tags, expected", [
    ("#mistake? text", ["#tactic-3?", "#tactic-4?"], "#tactic-3? #tactic-4? text"),
    ("#slow-30 #mistake? text", [], "#slow-30 text"),
    ("#mistake?", [], ""),
    ("#mistake text", ["#strategy?"], "#mistake text"),
])
def test_replace_tag(comment, new_tags, expected):
    node = comment_node(comment)
    replace_tag(node, "#mistake?", new_tags)
    assert node.comment == expected


def test_time_control():
    assert time_control(read_pgn("1. e4")) == (180, 2)
    assert time_control(read_pgn("1. e4", time_control="600")) == (600, 0)
    assert time_control(read_pgn("1. e4", time_control="-")) == (None, 0)
    assert time_control(read_pgn("1. e4", time_control=None)) == (None, 0)


def test_clock_before():
    game = read_pgn("1. e4 { [%clk 0:02:50] } e5 { [%clk 0:02:40] } 2. Nf3 { [%clk 0:02:30] } Nc6")
    assert [clock_before(n) for n in game.mainline()] == [180, 180, 170, 160]


def test_eval_change():
    game = read_pgn("1. e4 { [%eval 0.3] } e5 { [%eval 1.5] } 2. Nf3 { [%eval #-2] } Nc6")
    e4, e5, nf3, nc6 = game.mainline()
    assert eval_change(e4) == [0, 30]
    assert eval_change(e5) == [-30, -150]
    assert eval_change(nf3) == [150, -9998]
    with pytest.raises(ValueError, match=r"no eval after 2\.\.\. Nc6"):
        eval_change(nc6)


def test_evals_at_the_end_of_a_game():
    mate = read_pgn("1. f3 e5 2. g4 Qh4#").end()
    assert centipawns(mate, chess.BLACK) == 10000 and centipawns(mate, chess.WHITE) == -10000
    stalemate = read_pgn("1. Qg6", fen="7k/8/8/8/8/8/6Q1/K7 w - - 0 1").end()
    assert centipawns(stalemate, chess.WHITE) == 0


def test_engine_lines():
    e4 = read_pgn("""1. e4 e5 (1... d5) (1... c5 { #fish-1 } 2. Nf3 { #fish-1 } (2. c3 { #fish-2 }))
        (1... e6 { #fish-2 }) (1... -- { #fish-1 } 2. d4 { #fish-1 })""").next()
    assert [n.san() for n in best_line(e4)] == ["c5", "Nf3"]
    assert [n.san() for n in fish_moves(e4)] == ["c5", "e6"]
    assert [n.san() for n in best_line(pass_move(e4))] == ["d4"]
    assert pass_move(e4.next()) is None and best_line(e4.next()) == []


def test_lines_after_the_last_move():
    game = read_pgn("1. e4 e5 (1... e5 { #fish-1 } 2. Nf3 { #fish-1 }) (1... e5 2. Nc3 { #fish-1 })")
    assert [n.san() for n in best_line(game.end())] == ["Nc3"]


def test_lines_node_can_create_a_variation():
    game = read_pgn("1. e4 e5")
    end = game.end()
    assert lines_node(end) is end
    assert lines_node(end, create=True) is end.parent.variations[1]
    assert [n.san() for n in game.mainline()] == ["e4", "e5"]
