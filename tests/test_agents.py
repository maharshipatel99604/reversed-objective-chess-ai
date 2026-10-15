"""
tests/test_agents.py

Unit tests for AI agents:
1. RandomAgent legality.
2. GreedySacrificeAgent capture enforcement.
3. GreedySacrificeAgent preference for sacrificing higher-value pieces.
4. MinimaxAgent legality and depth execution.
5. MinimaxAgent forced win identification.
6. AlphaBetaAgent produces identical evaluation quality as Minimax.
7. AlphaBetaAgent successfully executes cutoffs (pruning_count > 0).
8. AlphaBetaAgent generates fewer nodes than Minimax on non-trivial positions.
9. Handling positions with forced moves / near-stalemate.
10. Handling promotion scenarios.
"""

import pytest
import chess
import chess.variant

from backend.engine.agents import (
    RandomAgent,
    GreedySacrificeAgent,
    MinimaxAgent,
    AlphaBetaAgent,
)
from backend.engine.evaluation import evaluate


def test_random_agent_returns_legal_move():
    """
    RandomAgent should always choose a move strictly within board.legal_moves.
    """
    agent = RandomAgent()
    board = chess.variant.AntichessBoard()

    move, stats = agent.get_move(board)
    assert move in board.legal_moves
    assert stats.nodes_generated == len(list(board.legal_moves))
    assert stats.nodes_expanded == 1


def test_greedy_captures_when_available():
    """
    Greedy agent must return a capture when captures are on the board.
    """
    agent = GreedySacrificeAgent()
    board = chess.variant.AntichessBoard()
    # White pawn on e4, Black pawn on d5
    board.set_fen("8/8/8/3p4/4P3/8/8/k7 w - - 0 1")

    move, stats = agent.get_move(board)
    assert board.is_capture(move)
    assert move == chess.Move.from_uci("e4d5")


def test_greedy_prefers_high_value_sacrifice():
    """
    Greedy agent should choose to move the Queen over a Pawn when both can capture,
    sacrificing higher-value material.
    """
    agent = GreedySacrificeAgent()
    board = chess.variant.AntichessBoard()
    # White Queen on e1 can capture Black pawn on e4.
    # White Pawn on d3 can also capture Black pawn on e4.
    # Black King on h8 is far away and not capturable.
    board.set_fen("7k/8/8/8/4p3/3P4/8/4Q3 w - - 0 1")

    move, stats = agent.get_move(board)
    assert board.is_capture(move)
    # The moving piece should be the Queen (e1e4) rather than the Pawn (d3e4)
    assert move == chess.Move.from_uci("e1e4"), f"Expected queen capture e1e4, got {move.uci()}"


def test_minimax_returns_legal_move():
    """
    MinimaxAgent returns a valid legal move across various depths.
    """
    board = chess.variant.AntichessBoard()
    for d in [1, 2, 3]:
        agent = MinimaxAgent(depth=d)
        move, stats = agent.get_move(board)
        assert move in board.legal_moves
        assert stats.nodes_generated > 0
        assert stats.nodes_expanded > 0


def test_minimax_finds_forced_win():
    """
    If White has 1 piece remaining and can force Black to capture it,
    Minimax (depth >= 2) must find a move that guarantees White's victory.
    """
    agent = MinimaxAgent(depth=2)
    board = chess.variant.AntichessBoard()
    # White has Bishop on c4. Black has Rook on e8 and King on h8.
    board.set_fen("4r2k/8/8/8/2B5/8/8/8 w - - 0 1")

    move, stats = agent.get_move(board)
    assert move in board.legal_moves

    # Push White's chosen move
    board.push(move)

    # Black's mandatory response should lead directly to White having 0 pieces (White win)
    black_moves = list(board.legal_moves)
    assert len(black_moves) > 0
    # Every forced response of Black must capture White's last piece
    for b_move in black_moves:
        board.push(b_move)
        assert len(board.pieces(chess.BISHOP, chess.WHITE)) == 0, "White should have 0 pieces left"
        assert board.is_game_over() is True, "Game should be over with White win"
        assert board.outcome().winner == chess.WHITE, "White must be the winner"
        board.pop()


def test_alphabeta_same_quality_as_minimax():
    """
    AlphaBeta and Minimax should arrive at the same move score at depth 3.
    """
    board = chess.variant.AntichessBoard()
    board.set_fen("rnbqkbnr/pppp1ppp/8/4p3/4P3/8/PPPP1PPP/RNBQKBNR w - - 0 2")

    minimax_agent = MinimaxAgent(depth=3)
    alphabeta_agent = AlphaBetaAgent(depth=3)

    m_move, m_stats = minimax_agent.get_move(board)
    ab_move, ab_stats = alphabeta_agent.get_move(board)

    # Evaluate the position resulting from each agent's move
    board.push(m_move)
    score_m = evaluate(board, perspective=chess.WHITE)
    board.pop()

    board.push(ab_move)
    score_ab = evaluate(board, perspective=chess.WHITE)
    board.pop()

    assert score_m == score_ab, f"Scores differ: Minimax {score_m} vs AlphaBeta {score_ab}"


def test_alphabeta_prunes():
    """
    On a standard starting position with depth 3 or 4, Alpha-Beta pruning
    must trigger cutoffs (pruning_count > 0).
    """
    agent = AlphaBetaAgent(depth=3)
    board = chess.variant.AntichessBoard()

    move, stats = agent.get_move(board)
    assert stats.pruning_count > 0, f"Expected pruning cutoffs, got {stats.pruning_count}"


def test_alphabeta_fewer_nodes_than_minimax():
    """
    At depth 3 on starting position, AlphaBeta should generate fewer or equal nodes than Minimax.
    """
    board = chess.variant.AntichessBoard()
    minimax_agent = MinimaxAgent(depth=3)
    alphabeta_agent = AlphaBetaAgent(depth=3)

    _, m_stats = minimax_agent.get_move(board)
    _, ab_stats = alphabeta_agent.get_move(board)

    assert ab_stats.nodes_generated <= m_stats.nodes_generated, (
        f"AlphaBeta generated {ab_stats.nodes_generated} nodes, Minimax generated {m_stats.nodes_generated}"
    )


def test_agents_handle_forced_single_move():
    """
    When only one capture exists, agents should handle it cleanly without redundant search.
    """
    board = chess.variant.AntichessBoard()
    # White pawn on e4, Black pawn on d5. Only e4xd5 is legal.
    board.set_fen("8/8/8/3p4/4P3/8/8/k7 w - - 0 1")

    for agent_cls in [RandomAgent, GreedySacrificeAgent, MinimaxAgent, AlphaBetaAgent]:
        agent = agent_cls()
        move, stats = agent.get_move(board)
        assert move == chess.Move.from_uci("e4d5")


def test_agents_handle_promotion():
    """
    When a pawn is on the 7th rank with no captures, agents must select a valid promotion move.
    """
    board = chess.variant.AntichessBoard()
    board.set_fen("8/4P3/8/8/8/8/8/k7 w - - 0 1")

    for agent_cls in [RandomAgent, GreedySacrificeAgent, MinimaxAgent, AlphaBetaAgent]:
        agent = agent_cls()
        move, stats = agent.get_move(board)
        assert move in board.legal_moves
        assert move.promotion is not None
