"""
tests/test_game_rules.py

Comprehensive tests verifying that python-chess's `chess.variant.AntichessBoard`
implements Antichess (Giveaway / Suicide chess) rules correctly:
1. Forced capture rule: if a capture is available, non-captures are illegal.
2. No capture position: regular non-capturing moves are legal.
3. King capturability: King is a regular piece, can be captured, no check/checkmate.
4. No castling: Castling rights do not exist in Antichess.
5. Pawn promotion: Pawns can promote to any piece including the King (Q, R, B, N, K).
6. Stalemate is a win: A player with no legal moves wins.
7. Lose all pieces is a win: A player who loses all their pieces wins.
8. Mandatory en passant: En passant is treated as a capture and is forced.
"""

import chess
import chess.variant
import pytest


def test_forced_capture():
    """
    Verify that in Antichess, if any capture is available, the player
    is forced to capture. Non-capturing moves must NOT be legal.
    """
    board = chess.variant.AntichessBoard()
    # Position: White pawn on e4, Black pawn on d5.
    # In standard chess, e4-e5 (push) would be legal alongside e4xd5 (capture).
    # In Antichess, exd5 is mandatory, so e4-e5 must NOT be legal.
    board.set_fen("8/8/8/3p4/4P3/8/8/8 w - - 0 1")

    legal_moves = list(board.legal_moves)
    assert len(legal_moves) > 0, "There should be at least one legal move."

    # Every single legal move must be a capture
    for move in legal_moves:
        assert board.is_capture(move), (
            f"Move {move.uci()} is not a capture, but captures are forced in Antichess!"
        )

    # Verify that the capture move e4xd5 is indeed the legal move
    assert chess.Move.from_uci("e4d5") in legal_moves
    assert chess.Move.from_uci("e4e5") not in legal_moves


def test_no_capture_allows_any_move():
    """
    When no capturing moves are available, normal non-capturing moves are legal.
    """
    board = chess.variant.AntichessBoard()
    # White pawn on e2, Black pawn on e7. Pawns face each other with no captures.
    board.set_fen("8/4p3/8/8/8/8/4P3/8 w - - 0 1")

    legal_moves = list(board.legal_moves)
    assert len(legal_moves) > 0, "Pawn should be able to move forward."

    # Since no captures exist anywhere on the board, all moves must be non-captures
    for move in legal_moves:
        assert not board.is_capture(move), "No capture should exist in this position."

    # Standard pawn pushes must be allowed
    assert chess.Move.from_uci("e2e3") in legal_moves
    assert chess.Move.from_uci("e2e4") in legal_moves


def test_king_is_capturable():
    """
    In Antichess, the King is treated like an ordinary piece and can be captured.
    There is no check or checkmate.
    """
    board = chess.variant.AntichessBoard()
    # White rook on a1, Black king on a8.
    board.set_fen("k7/8/8/8/8/8/8/R7 w - - 0 1")

    capture_king_move = chess.Move.from_uci("a1a8")
    assert capture_king_move in board.legal_moves, (
        "Rook should be allowed to capture King directly."
    )

    # Execute the capture
    board.push(capture_king_move)

    # The King on a8 should now be replaced by White's Rook
    piece_at_a8 = board.piece_at(chess.A8)
    assert piece_at_a8 == chess.Piece(chess.ROOK, chess.WHITE)

    # Black should have no King remaining on the board
    assert len(board.pieces(chess.KING, chess.BLACK)) == 0


def test_no_castling():
    """
    In Antichess, castling is not permitted.
    Starting FEN has no castling rights ('-') and castling moves never appear in legal moves.
    """
    board = chess.variant.AntichessBoard()

    # Antichess standard starting FEN has '-' in the castling field
    fen_parts = board.fen().split()
    assert fen_parts[2] == "-", f"Expected castling field '-' in FEN, got {fen_parts[2]}"
    assert board.castling_rights == 0
    assert not board.has_castling_rights(chess.WHITE)
    assert not board.has_castling_rights(chess.BLACK)

    # Even if pieces between King and Rook are completely cleared, castling is still illegal
    board.set_fen("8/8/8/8/8/8/8/R3K2R w - - 0 1")
    for move in board.legal_moves:
        assert move.uci() not in ["e1g1", "e1c1"], (
            f"Castling move {move.uci()} found in legal moves, but castling is forbidden!"
        )


def test_promotion_to_king():
    """
    In Antichess, pawns can promote to any piece including the King (Q, R, B, N, K).
    This is unique to Antichess because having another King can help sacrifice it.
    """
    board = chess.variant.AntichessBoard()
    # White pawn on e7 about to promote to 8th rank, Black king on a1
    board.set_fen("8/4P3/8/8/8/8/8/k7 w - - 0 1")

    king_promotion = chess.Move(chess.E7, chess.E8, promotion=chess.KING)
    assert king_promotion in board.legal_moves, (
        "Pawn should be able to promote to King in Antichess."
    )

    # Push the King promotion and verify the square has a White King
    board.push(king_promotion)
    assert board.piece_at(chess.E8) == chess.Piece(chess.KING, chess.WHITE)


def test_stalemate_is_win():
    """
    In Antichess, if the player to move has pieces remaining but has NO legal moves
    (stalemate), that player WINS the game.
    """
    board = chess.variant.AntichessBoard()
    # White pawn on a2 blocked by Black pawn on a3. White to move has no legal moves.
    board.set_fen("8/8/8/8/8/p7/P7/8 w - - 0 1")

    assert len(list(board.legal_moves)) == 0, "White should have no legal moves."
    assert board.is_game_over() is True, "Game should be game over (stalemate)."
    assert board.is_variant_win() is True, "Stalemated player wins in Antichess."
    assert board.outcome().winner == chess.WHITE, "Outcome winner should be White."


def test_lose_all_pieces_is_win():
    """
    In Antichess, the primary objective is to lose all pieces.
    When a player has 0 pieces left on their turn, they win!
    """
    board = chess.variant.AntichessBoard()
    # Black rook on a8, White pawn on a7. Black's turn to move.
    board.set_fen("r7/P7/8/8/8/8/8/8 b - - 0 1")

    # Black is forced to capture White's only piece
    board.push_san("Rxa7")

    # Now it is White's turn, and White has 0 pieces remaining
    assert board.turn == chess.WHITE
    assert len(board.pieces(chess.PAWN, chess.WHITE)) == 0
    assert not board.occupied_co[chess.WHITE]

    assert board.is_variant_end() is True, "Game should end when a player has 0 pieces."
    assert board.is_variant_win() is True, "Player with 0 pieces wins in Antichess."


def test_en_passant_forced():
    """
    En passant captures count as regular captures and are mandatory
    when no other capture is possible (or along with other captures).
    """
    board = chess.variant.AntichessBoard()
    # White pawn on e5. Black pawn on d7 moves to d5.
    board.set_fen("8/3p4/8/4P3/8/8/8/8 b - - 0 1")
    board.push_san("d5")

    # Now Black has played d5, enabling en passant on d6.
    # White pawn on e5 has: e5-e6 (non-capture) and e5xd6 (en passant capture).
    # Since capturing is mandatory, only e5xd6 must be legal!
    legal_moves = list(board.legal_moves)
    ep_move = chess.Move.from_uci("e5d6")

    assert ep_move in legal_moves, "En passant capture must be legal."
    assert all(board.is_capture(m) for m in legal_moves), "All legal moves must be captures."
    assert chess.Move.from_uci("e5e6") not in legal_moves, (
        "Non-capturing push should be illegal when an en passant capture exists."
    )
