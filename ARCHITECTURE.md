# Etude: architecture

How the code is organised.

## 1. Principles

1. **One file per analysis, exercise type or stat.** Adding one means adding a file and registering it in `main.py`.
2. **Pure functions.** Data in, new data out. The input is never changed.
3. **The PGN is the only state.** Results go into what python-chess provides: comments, `[%eval]`, `[%clk]`, `[%cal]`, variations, headers. No custom attributes on games or nodes.
5. **`main.py` does all input and output.** Nothing else reads files, prints or parses arguments.

## 2. Folders

```
main.py        arguments, input, routing, output
common.py      shared helpers
analyses/      1 game in, the same game annotated out
exercises/     1 annotated game in, several games out
stats/         many games in, data for graphs out
```

## 3. main.py

- Parse arguments.
- Read the input PGN games.
- Route: each command maps games to functions.
- Write the output.

Games are independent, so several run at once in threads, each with its own Stockfish process.

## 4. common.py

Helpers used by two or more modules. Anything else stays local to its module.

## 5. Module types

| Folder | Function |
|---|---|
| `analyses/` | `analyze(game, ctx) -> Game` |
| `exercises/` | `exercises(game, ctx) -> list of Game` |
| `stats/` (draft) | `stats(games, ctx) -> table for a library like pandas (TBD)` |

`ctx` is read-only and holds dynamic things: command arguments (such as the player name) and long-lived objects (such as the engine). It is passed alongside the game, never attached to it. Thresholds are constants in the file that uses them.

The pattern for an analysis:

```python
def analyze(game, ctx):
    game = copy_game(game)
    for node in player_moves(game, ctx.player):
        if ...:
            add_tag(node, "#tag")
    return game
```

**Tags** come first in the move comment, then your prose, then the commands python-chess manages:

```
24... c5 { #tag #tag? your own text [%eval 4.1] [%clk 0:01:12] }
```

## 6. Engine

We use PGN as a cache of evals and best engine lines.
Once evaluated, we reuse the PGN data instead of asking the engine again.

## 7. Python

The macOS Python (3.9) and python-chess 1.11, as in `.venv`. This version joins all comments of a move into one string, so saving merges separate comment blocks.

## 8. Tests

A short PGN in, the expected PGN out. Modules that use the engine get a fake one with prepared lines, so tests are fast and need no Stockfish.
