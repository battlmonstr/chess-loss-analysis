import threading

import chess.pgn
import pytest

import main
from common import get_tags
from testing import FakeEngine

GAMES = """[White "me"]
[Black "a"]
[Result "0-1"]
[TimeControl "180+2"]

1. e4 { note [%clk 0:02:59] } e5 { [%clk 0:02:59] } 2. Nf3 { [%clk 0:02:20] } Nc6 { [%clk 0:02:58] } 0-1

[White "b"]
[Black "me"]
[Result "1-0"]
[TimeControl "180+2"]

1. d4 { [%clk 0:02:59] } d5 (1... Nf6) { [%clk 0:02:59] } 1-0

"""


class StubEngine(FakeEngine):
    def configure(self, options):
        assert options == {"Threads": 1, "Hash": 128}

    def close(self):
        self.is_closed = True


@pytest.fixture
def engines(monkeypatch):
    created = []

    def popen_uci(command):
        assert command == "stockfish"
        created.append(StubEngine())
        return created[-1]

    monkeypatch.setattr("chess.engine.SimpleEngine.popen_uci", popen_uci)
    return created


@pytest.fixture
def pgn(tmp_path):
    path = tmp_path / "input.pgn"
    path.write_text(GAMES, encoding="utf-8")
    return path


def run(monkeypatch, *args):
    monkeypatch.setattr("sys.argv", ["main.py", *map(str, args)])
    main.main()


def read(path):
    with open(path, encoding="utf-8") as f:
        return list(iter(lambda: chess.pgn.read_game(f), None))


def test_no_functions_change_nothing(pgn):
    games = main.read_games(pgn)
    result = main.run_all([], games, "me", 2, None)
    assert [str(game) for game in result] == [str(game) for game in games]


def test_results_keep_the_order_when_a_later_game_finishes_first(pgn):
    games = main.read_games(pgn)
    second_is_done = threading.Event()

    def function(game, ctx):
        if game.headers["White"] == "me":
            assert second_is_done.wait(5)
        else:
            second_is_done.set()
        return game

    assert main.run_all([function], games, "me", 2, None) == games


@pytest.mark.parametrize("done, seconds, expected", [
    (1, 30, "1 of 192, 1:35:30 left"),
    (96, 1800, "96 of 192, 0:30:00 left"),
    (192, 3600, "192 of 192, 0:00:00 left"),
])
def test_progress(done, seconds, expected):
    assert main.progress(done, 192, seconds) == expected


def test_annotate(monkeypatch, pgn, engines):
    output = pgn.with_name("output.pgn")
    run(monkeypatch, "annotate", pgn, "-o", output, "--workers", 1)
    first, second = read(output)
    assert first.next().comment == "note [%clk 0:02:59] [%eval 0.00,18]"
    assert get_tags(first.end().parent) == ["#slow-41?", "#quiet?"]
    assert second.headers["Black"] == "me"
    assert "Orientation" not in first.headers and second.headers["Orientation"] == "black"
    assert len(engines) == 1 and engines[0].is_closed


def test_annotate_is_both_steps(monkeypatch, pgn, engines):
    evaled, annotated, direct = (pgn.with_name(name) for name in ("evaled.pgn", "annotated.pgn", "direct.pgn"))
    run(monkeypatch, "eval_mistakes", pgn, "-o", evaled)
    engine_count = len(engines)
    run(monkeypatch, "annotate_evaled", evaled, "-o", annotated)
    assert len(engines) == engine_count
    run(monkeypatch, "annotate", pgn, "-o", direct)
    assert annotated.read_text() == direct.read_text()


@pytest.mark.parametrize("tag", ["fish", "#fish"])
def test_remove_lines(monkeypatch, pgn, engines, tag):
    annotated, cleaned = pgn.with_name("annotated.pgn"), pgn.with_name("cleaned.pgn")
    run(monkeypatch, "annotate", pgn, "-o", annotated)
    assert "#fish" in annotated.read_text()
    run(monkeypatch, "remove_lines", tag, annotated, "-o", cleaned)
    assert "#fish" not in cleaned.read_text()
    first, second = read(cleaned)
    assert get_tags(first.end().parent) == ["#slow-41?", "#quiet?"]
    assert [node.san() for node in second.next().variations] == ["d5", "Nf6"]


def test_remove_lines_needs_no_player(monkeypatch, pgn):
    pgn.write_text(GAMES.split("\n\n[White")[0] + "\n")
    run(monkeypatch, "remove_lines", "fish", pgn, "-o", pgn)
    assert len(read(pgn)) == 1


def test_orientation(monkeypatch, pgn):
    run(monkeypatch, "orientation", pgn, "-o", pgn)
    assert [game.headers.get("Orientation") for game in read(pgn)] == [None, "black"]


def test_skip(monkeypatch, capsys, pgn):
    run(monkeypatch, "annotate_evaled", pgn, "--skip", 1)
    captured = capsys.readouterr()
    # The player is still detected from the first 2 games.
    assert '[White "b"]' in captured.out and '[White "me"]' not in captured.out
    assert captured.err == "1 of 1, 0:00:00 left\n"


def test_skip_keeps_the_game_numbers(monkeypatch, pgn):
    pgn.write_text(GAMES.replace("d5 (1... Nf6) {", "d5 (1... Nf6) { #strategy?"))
    with pytest.raises(SystemExit, match="error: game 2"):
        run(monkeypatch, "annotate_evaled", pgn, "--skip", 1)


def test_writes_to_stdout(monkeypatch, capsys, pgn):
    run(monkeypatch, "annotate_evaled", pgn)
    assert '[White "b"]' in capsys.readouterr().out


def test_an_error_names_the_game_and_the_move(monkeypatch, pgn):
    pgn.write_text(GAMES.replace("2. Nf3 {", "2. Nf3 { #strategy?"))
    with pytest.raises(SystemExit, match=r"error: game 1 \(me - a\): no eval after 1\.\.\. e5"):
        run(monkeypatch, "annotate_evaled", pgn)


def test_player_must_be_known(monkeypatch, pgn):
    pgn.write_text(GAMES.split("\n\n[White")[0] + "\n")
    with pytest.raises(SystemExit, match="please specify --player"):
        run(monkeypatch, "annotate_evaled", pgn)
    with pytest.raises(SystemExit, match=r"game 1 \(me - a\): stranger is not a player"):
        run(monkeypatch, "annotate_evaled", pgn, "--player", "stranger")


def test_broken_game(monkeypatch, pgn):
    pgn.write_text(GAMES.replace("1. d4", "1. d5"))
    with pytest.raises(SystemExit, match=r"error: game 2 \(b - me\): illegal san"):
        run(monkeypatch, "annotate_evaled", pgn)


def test_missing_engine(monkeypatch, pgn):
    monkeypatch.setattr(main, "ENGINE", "no-such-engine")
    with pytest.raises(SystemExit, match="no-such-engine"):
        run(monkeypatch, "annotate", pgn)


def test_output_can_replace_the_input(monkeypatch, pgn):
    run(monkeypatch, "annotate_evaled", pgn, "-o", pgn)
    assert len(read(pgn)) == 2


def test_an_error_keeps_the_existing_output(monkeypatch, pgn):
    output = pgn.with_name("output.pgn")
    output.write_text("old")
    pgn.write_text(GAMES.replace("d5 (1... Nf6) {", "d5 (1... Nf6) { #strategy?"))
    with pytest.raises(SystemExit, match="error: game 2"):
        run(monkeypatch, "annotate_evaled", pgn, "-o", output)
    assert output.read_text() == "old"


@pytest.mark.parametrize("names, hero", [
    ([("me", "a"), ("b", "me")], "me"),
    ([("me", "a"), ("me", "a")], None),
    ([("c", "a"), ("b", "me")], None),
    ([("me", "a")], None),
])
def test_detect_hero(names, hero):
    games = []
    for white, black in names:
        games.append(chess.pgn.Game({"White": white, "Black": black}))
    assert main.detect_hero(games) == hero
