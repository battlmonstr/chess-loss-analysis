import pytest

import analyses.remove_lines
from testing import analyze, read_pgn


def run(moves, tag="#fish"):
    game = analyze(analyses.remove_lines, read_pgn(moves), tag=tag)
    return " ".join(str(game).split("\n\n")[1].split())


def test_removes_lines_with_their_branches():
    assert run("""1. e4 { #mistake? } (1. d4 { #fish-1 } d5 { #fish-1 } (1... Nf6 { #fish-2 }) 2. c4 { #fish-1 })
        (1. c4 { #fish-2 }) (1. -- { #fish-1 } e5 { #fish-1 }) 1... e5""") == "1. e4 { #mistake? } 1... e5 0-1"


def test_keeps_other_lines():
    moves = "1. e4 ( 1. d4 { my note } 1... d5 ) 1... e5 ( 1... c5 { #plan } ) 2. Nf3 0-1"
    assert run(moves[:-4]) == moves


def test_keeps_own_moves_after_a_tagged_line():
    assert run("1. e4 (1. d4 { #fish-1 } d5 { #fish-1 } 2. c4 { #fish-1 } (2. Nf3 e6 { #fish-1 })) 1... e5") \
        == "1. e4 ( 1. d4 { #fish-1 } 1... d5 { #fish-1 } 2. Nf3 ) 1... e5 0-1"


def test_removes_tagged_moves_after_own_line():
    assert run("1. e4 (1. d4 d5 2. c4 { #fish-1 }) 1... e5") == "1. e4 ( 1. d4 d5 ) 1... e5 0-1"


def test_line_after_the_last_move():
    assert run("1. e4 e5 (1... c5) (1... e5 2. Nf3 { #fish-1 } (2. d4 { #fish-2 }))") == "1. e4 e5 ( 1... c5 ) 0-1"
    assert run("1. e4 e5 (1... e5 2. Nf3 { #fish-1 } (2. d4))") == "1. e4 e5 ( 1... e5 2. d4 ) 0-1"


@pytest.mark.parametrize("tag, expected", [
    ("#fish-2", "1. e4 ( 1. d4 { #fish-1 } ) 1... e5 0-1"),
    ("#fish-1", "1. e4 ( 1. c4 { #fish-2 } ) 1... e5 0-1"),
    ("#slow", "1. e4 ( 1. d4 { #fish-1 } ) ( 1. c4 { #fish-2 } ) 1... e5 0-1"),
])
def test_tag_with_a_number(tag, expected):
    assert run("1. e4 (1. d4 { #fish-1 }) (1. c4 { #fish-2 }) 1... e5", tag) == expected


def test_never_removes_game_moves():
    assert run("1. e4 { #fish-1 } e5 { #fish-1 }") == "1. e4 { #fish-1 } 1... e5 { #fish-1 } 0-1"
