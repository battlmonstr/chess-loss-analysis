"""Adds everything the later analyses need from the engine to the player's moves with a given tag.

It looks at the positions before the move (what was missed) and after it (what was allowed).
"""
import chess

from common import add_line, ask_engine, best_line, copy_game, fish_moves, has_tag, lines_node, \
    pass_move, player_moves

LINES = 3
LINE_PLIES = 10
PASS_PLIES = 4
# For the many positions along the best line, where a rough eval is enough.
LINE_DEPTH = 10


def analyze(game, ctx):
    game = copy_game(game)
    for node in player_moves(game, ctx.player):
        if not has_tag(node, ctx.tag):
            continue
        add_lines(node.parent, ctx.engine)
        add_pass(node.parent, ctx.engine)
        if not node.board().is_game_over():
            add_lines(node, ctx.engine)
    return game


def add_lines(node, engine):
    """Add the best lines at a position, the evals along the best one, and a pass after its first move."""
    if not has_evals(node):
        parent = lines_node(node, create=True)
        lines = ask_engine(engine, node.board(), LINES)
        for old in fish_moves(node):
            parent.remove_variation(old)
        for i, (score, moves) in enumerate(lines):
            add_line(parent, moves if i == 0 else moves[:1], f"#fish-{i + 1}", score)

    line = best_line(node)
    for step in line[:LINE_PLIES]:
        add_step_evals(step, engine)
    add_pass(line[0], engine)


def has_evals(node):
    """Tell if a position already has the evals of its best moves."""
    evaluated = [n for n in fish_moves(node) if n.eval() is not None]
    return len(evaluated) >= min(LINES, node.board().legal_moves.count())


def add_step_evals(node, engine):
    """Add the evals of the best moves at a step of the best line, as variations of one move."""
    board = node.board()
    if board.is_game_over() or has_evals(node):
        return
    number = 2
    for score, moves in ask_engine(engine, board, LINES, LINE_DEPTH):
        next_move = next((n for n in fish_moves(node) if n.move == moves[0]), None)
        if next_move is not None:
            next_move.set_eval(score)
        else:
            add_line(node, moves[:1], f"#fish-{number}", score)
            number += 1


def add_pass(node, engine):
    """Add a pass at a position, and the best line after it."""
    board = node.board()
    if board.is_check() or board.is_game_over() or pass_move(node) is not None:
        return
    passed = lines_node(node, create=True).add_variation(chess.Move.null(), comment="#fish-1")
    # Without the move history, because engines don't know passes.
    board = chess.Board(passed.board().fen())
    if board.is_game_over():
        return
    [(score, moves)] = ask_engine(engine, board)
    passed.set_eval(score)
    add_line(passed, moves[:PASS_PLIES], "#fish-1", score)
