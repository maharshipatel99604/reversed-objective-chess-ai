"""
tests/test_evaluation.py

Unit tests for the heuristic evaluation function in Antichess.
Verifies that:
1. Positions with fewer own pieces score higher (reversed objective).
2. Positions with more own pieces score lower.
3. Terminal win states evaluate to +INF.
4. Terminal loss states evaluate to -INF.
5. Symmetric initial/custom positions evaluate close to 0.
"""

import pytest
import chess
import chess.variant

from backend.engine.evaluation import evaluate, INF, count_pieces, calculate_material


def test_only_opponent_pieces_scores_high():
    """
    If White has only 1 pawn and Black has 5 pieces, White is much closer
    to shedding all material. Thus, from White's perspective, this should score high.
    """
    board = chess.variant.AntichessBoard()
    # White has pawn on e2; Black has full back rank or several pieces
    board.set_fen("rnbqkbnr/8/8/8/8/8/4P3/8 w - - 0 1")

    score_white = evaluate(board, perspective=chess.WHITE)
    assert score_white > 0, f"White has far fewer pieces, score should be positive: {score_white}"


def test_only_own_pieces_scores_low():
    """
    If White has many pieces and Black has only 1 piece, Black is winning.
    White's evaluation should be negative.
    """
    board = chess.variant.AntichessBoard()
    # White has queen, rook, bishop; Black has only 1 pawn
    board.set_fen("8/4p3/8/8/8/8/8/RNBQK3 w - - 0 1")

    score_white = evaluate(board, perspective=chess.WHITE)
    assert score_white < 0, f"White has far more pieces, score should be negative: {score_white}"


def test_terminal_win_returns_inf():
    """
    When the evaluated player has 0 pieces remaining, evaluate must return +INF.
    """
    board = chess.variant.AntichessBoard()
    # White has 0 pieces, Black has a king on a8.
    board.set_fen("k7/8/8/8/8/8/8/8 w - - 0 1")

    score_white = evaluate(board, perspective=chess.WHITE)
    assert score_white == INF, f"White with 0 pieces should have +INF, got {score_white}"


def test_terminal_loss_returns_neg_inf():
    """
    When the opponent has 0 pieces remaining, evaluate must return -INF.
    """
    board = chess.variant.AntichessBoard()
    # White has king on a1, Black has 0 pieces.
    board.set_fen("8/8/8/8/8/8/8/K7 w - - 0 1")

    score_white = evaluate(board, perspective=chess.WHITE)
    assert score_white == -INF, f"White when opponent has 0 pieces should have -INF, got {score_white}"


def test_symmetric_position_near_zero():
    """
    Symmetric positions (like the starting board) should have score 0 (or near 0 without capture bonus).
    """
    board = chess.variant.AntichessBoard()
    score_white = evaluate(board, perspective=chess.WHITE)
    score_black = evaluate(board, perspective=chess.BLACK)

    # In initial position, no captures exist for either side, material is equal
    assert score_white == 0.0, f"Starting position for White should evaluate to 0.0, got {score_white}"
    assert score_black == 0.0, f"Starting position for Black should evaluate to 0.0, got {score_black}"
