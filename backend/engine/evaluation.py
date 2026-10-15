"""
Evaluation module for Reversed-Objective Chess (Antichess).

In standard chess, having more pieces is advantageous. In Antichess (also known
as Losing Chess or Giveaway Chess), the objective is REVERSED:
1. The first player to lose all their pieces WINS.
2. If a player is stalemated (has pieces remaining but has no legal moves), that
   player also WINS.
3. Captures are strictly MANDATORY. If a player can capture, they must capture.
4. There is no check or checkmate; kings are ordinary capturable pieces.
5. Pawns can promote to Kings in addition to standard Queen/Rook/Bishop/Knight.

Evaluation logic:
- Positive score indicates that the evaluated player is winning (closer to losing all pieces).
- Negative score indicates that the opponent is winning.
- Terminal states return +INF (win) or -INF (loss).
"""

from typing import Optional
import chess
import chess.variant

# Standard relative piece values used for material scoring.
# Note that King is valued at 4 since it is an ordinary piece in antichess.
PIECE_VALUES: dict[chess.PieceType, int] = {
    chess.PAWN: 1,
    chess.KNIGHT: 3,
    chess.BISHOP: 3,
    chess.ROOK: 5,
    chess.QUEEN: 9,
    chess.KING: 4,
}

INF: float = float("inf")


def count_pieces(board: chess.variant.AntichessBoard, color: chess.Color) -> int:
    """
    Count the total number of pieces remaining for a given color.
    
    Safe against captured kings: we query board.pieces(...) which returns
    an empty SquareSet if the king (or any other piece) is absent.
    """
    return sum(len(board.pieces(pt, color)) for pt in PIECE_VALUES)


def calculate_material(board: chess.variant.AntichessBoard, color: chess.Color) -> int:
    """
    Calculate the total material weight for a given color.
    
    Material = sum(piece_value * count) for each piece type.
    """
    return sum(len(board.pieces(pt, color)) * PIECE_VALUES[pt] for pt in PIECE_VALUES)


def evaluate(board: chess.variant.AntichessBoard, perspective: Optional[chess.Color] = None) -> float:
    """
    Evaluate the board state.
    
    By default, evaluates from the perspective of the player whose turn it is
    (`board.turn`). If `perspective` is explicitly provided, evaluates from
    that player's point of view.
    
    In Antichess:
    - Having FEWER pieces is BETTER (you want to lose all pieces).
    - A positive score means the perspective player is winning.
    
    Terminal states:
    - Perspective player has 0 pieces remaining  → +INF (perspective won)
    - Perspective player is stalemated           → +INF (stalemate is a win in Antichess)
    - Opponent has 0 pieces remaining            → -INF (opponent won)
    - Opponent is stalemated                     → -INF (opponent won)
    - Draw (e.g. repetition or 50-move rule)     → 0.0
    
    Heuristic (non-terminal states):
        score = (opponent_material - my_material) * 10 + capture_availability_bonus
        
    Where:
        - capture_availability_bonus = +5.0 if perspective player has forced captures,
          as captures force material shedding and restrict opponent counterplay.
    """
    if perspective is None:
        perspective = board.turn
    
    opponent = not perspective
    
    # 1. DIRECT PIECE COUNT TERMINAL CHECKS
    # The primary objective of Antichess: lose all pieces.
    my_piece_count = count_pieces(board, perspective)
    opp_piece_count = count_pieces(board, opponent)
    
    if my_piece_count == 0:
        return INF
    if opp_piece_count == 0:
        return -INF
    
    # 2. PYTHON-CHESS VARIANT CHECKS (handles variant win/loss and stalemate)
    # Note: board.is_variant_win() checks if the player whose turn it is has won.
    if board.is_variant_win():
        return INF if board.turn == perspective else -INF
    if board.is_variant_loss():
        return -INF if board.turn == perspective else INF

    # Check stalemate explicitly: if the player to move has no legal moves,
    # under Antichess rules the stalemated player WINS.
    legal_moves = list(board.legal_moves)
    if not legal_moves:
        # Side to move has no legal moves -> they win!
        return INF if board.turn == perspective else -INF
    
    # 3. DRAW CHECKS (e.g., threefold repetition, 50-move rule)
    if board.is_game_over():
        outcome = board.outcome()
        if outcome is not None and outcome.winner is None:
            return 0.0
        if outcome is not None:
            return INF if outcome.winner == perspective else -INF

    # 4. HEURISTIC EVALUATION FOR NON-TERMINAL STATES
    my_material = calculate_material(board, perspective)
    opp_material = calculate_material(board, opponent)
    
    # In antichess, we want opp_material to be larger than my_material
    material_diff = opp_material - my_material
    
    # Capture availability bonus:
    # Having capture moves is beneficial because it forces piece exchanges.
    # If it is perspective's turn and captures exist, bonus is +5.0.
    # If it is opponent's turn and opponent has captures, it benefits opponent (-5.0 for us).
    has_captures = any(board.is_capture(move) for move in legal_moves)
    if board.turn == perspective:
        capture_bonus = 5.0 if has_captures else 0.0
    else:
        capture_bonus = -5.0 if has_captures else 0.0
    
    score = float(material_diff * 10 + capture_bonus)
    return score
