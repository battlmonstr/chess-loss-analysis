"""Adds an eval to every move, and the best engine line for every position."""
from common import ENGINE_DEPTH, add_line, ask_engine, best_line, copy_game, lines_node


def analyze(game, ctx):
    game = copy_game(game)
    for node in list(game.mainline()):
        board = node.board()
        if board.is_game_over() or (node.eval() is not None and best_line(node)):
            continue
        [(score, moves)] = ask_engine(ctx.engine, board)
        node.set_eval(score, ENGINE_DEPTH)
        if not best_line(node):
            add_line(lines_node(node, create=True), moves, "#fish-1", score)
    return game
