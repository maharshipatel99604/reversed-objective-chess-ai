"""
AI Agents module for Reversed-Objective Chess (Antichess).

Implements four distinct decision-making algorithms:
1. RandomAgent: Baseline agent making uniformly random legal moves.
2. GreedySacrificeAgent: Heuristic agent prioritizing sacrificing its highest-value piece
   (shedding high-value material quickly is advantageous in Antichess).
3. MinimaxAgent: Depth-limited Minimax search exploring the game tree.
4. AlphaBetaAgent: Minimax search optimized with Alpha-Beta pruning to eliminate
   subtrees that cannot influence the final decision.
"""

from abc import ABC, abstractmethod
import random
import time
from typing import Optional

import chess
import chess.variant

from .evaluation import evaluate, PIECE_VALUES, INF
from .stats import SearchStats


class BaseAgent(ABC):
    """
    Abstract base class for all Antichess AI agents.
    """

    def __init__(self, name: str):
        self.name = name

    @abstractmethod
    def get_move(self, board: chess.variant.AntichessBoard) -> tuple[chess.Move, SearchStats]:
        """
        Given the current board state, determine and return the best move
        along with performance statistics for the decision.
        """
        pass


class RandomAgent(BaseAgent):
    """
    Baseline agent that selects uniformly at random from all legal moves.
    
    Since captures are compulsory in Antichess, if any capture exists,
    AntichessBoard.legal_moves will contain ONLY captures, so RandomAgent
    will automatically pick randomly among available captures.
    """

    def __init__(self, name: str = "Random"):
        super().__init__(name)

    def get_move(self, board: chess.variant.AntichessBoard) -> tuple[chess.Move, SearchStats]:
        start_time = time.perf_counter()
        stats = SearchStats()

        legal_moves = list(board.legal_moves)
        if not legal_moves:
            raise ValueError("No legal moves available for agent.")

        chosen_move = random.choice(legal_moves)

        stats.nodes_generated = len(legal_moves)
        stats.nodes_expanded = 1
        stats.max_depth_reached = 1
        stats.execution_time_ms = (time.perf_counter() - start_time) * 1000.0

        return chosen_move, stats


class GreedySacrificeAgent(BaseAgent):
    """
    Greedy agent adhering to the reversed objective:
    
    1. If captures exist, choose the move that sacrifices the highest-value
       moving piece (e.g. Queen > Rook > Bishop/Knight > Pawn).
    2. For promotions, always promote to King (since a King has limited mobility
       and is difficult to sacrifice, preventing our own accidental winning,
       or strategically stalling opponent options).
    3. If no captures exist, pick move that moves pieces toward capture or random legal move.
    """

    def __init__(self, name: str = "Greedy-Sacrifice"):
        super().__init__(name)

    def get_move(self, board: chess.variant.AntichessBoard) -> tuple[chess.Move, SearchStats]:
        start_time = time.perf_counter()
        stats = SearchStats()

        legal_moves = list(board.legal_moves)
        if not legal_moves:
            raise ValueError("No legal moves available for agent.")

        stats.nodes_generated = len(legal_moves)
        stats.nodes_expanded = 1
        stats.max_depth_reached = 1

        my_color = board.turn
        # Check if legal moves are captures (in Antichess, if one is a capture, ALL are captures)
        captures = [m for m in legal_moves if board.is_capture(m)]

        if captures:
            # 1-step greedy capture: sacrifice our highest-value moving piece,
            # breaking ties by immediate board evaluation after the move.
            best_moves = []
            best_score = (-INF, -INF)

            for move in captures:
                piece = board.piece_at(move.from_square)
                val = float(PIECE_VALUES.get(piece.piece_type, 1)) if piece else 1.0

                # Prioritize promoting to King if promotion
                if move.promotion == chess.KING:
                    val += 0.5

                board.push(move)
                imm_eval = evaluate(board, perspective=my_color)
                board.pop()

                score_tuple = (val, imm_eval)
                if score_tuple > best_score:
                    best_score = score_tuple
                    best_moves = [move]
                elif score_tuple == best_score:
                    best_moves.append(move)

            chosen_move = random.choice(best_moves)
        else:
            # Non-capture moves: evaluate each legal move 1 step ahead (best immediate move at a time)
            best_moves = []
            best_score = -INF

            for move in legal_moves:
                score = 0.0
                if move.promotion == chess.KING:
                    score += 5.0

                board.push(move)
                opp_moves = list(board.legal_moves)
                opp_captures = [m for m in opp_moves if board.is_capture(m)]
                if opp_captures:
                    max_sacrificed = 0
                    for cap in opp_captures:
                        victim = board.piece_at(cap.to_square)
                        if victim:
                            max_sacrificed = max(max_sacrificed, PIECE_VALUES.get(victim.piece_type, 1))
                    score += max_sacrificed * 10.0

                imm_eval = evaluate(board, perspective=my_color)
                board.pop()

                total_score = score + imm_eval
                if total_score > best_score:
                    best_score = total_score
                    best_moves = [move]
                elif total_score == best_score:
                    best_moves.append(move)

            chosen_move = random.choice(best_moves)

        stats.execution_time_ms = (time.perf_counter() - start_time) * 1000.0
        return chosen_move, stats


class MinimaxAgent(BaseAgent):
    """
    Depth-limited Minimax search agent.
    
    Explores the game tree to a fixed depth without pruning.
    Serves as the benchmark to demonstrate the exponential reduction in nodes
    achieved by Alpha-Beta pruning.
    """

    def __init__(self, name: str = "Minimax", depth: int = 4):
        super().__init__(name)
        self.depth = depth

    def get_move(self, board: chess.variant.AntichessBoard) -> tuple[chess.Move, SearchStats]:
        start_time = time.perf_counter()
        stats = SearchStats()

        legal_moves = list(board.legal_moves)
        if not legal_moves:
            raise ValueError("No legal moves available.")

        # If only one legal move exists (common due to forced captures), play immediately
        if len(legal_moves) == 1:
            stats.nodes_generated = 1
            stats.nodes_expanded = 1
            stats.max_depth_reached = 1
            stats.execution_time_ms = (time.perf_counter() - start_time) * 1000.0
            return legal_moves[0], stats

        perspective = board.turn
        best_score = -INF
        best_moves = []

        stats.nodes_expanded += 1
        stats.nodes_generated += len(legal_moves)

        for move in legal_moves:
            board.push(move)
            # Next depth level is minimizing (opponent's turn)
            score = self._minimax(board, self.depth - 1, False, perspective, stats, 1)
            board.pop()

            if score > best_score:
                best_score = score
                best_moves = [move]
            elif score == best_score:
                best_moves.append(move)

        chosen_move = random.choice(best_moves) if best_moves else legal_moves[0]
        stats.execution_time_ms = (time.perf_counter() - start_time) * 1000.0
        return chosen_move, stats

    def _minimax(
        self,
        board: chess.variant.AntichessBoard,
        depth: int,
        is_maximizing: bool,
        perspective: chess.Color,
        stats: SearchStats,
        current_ply: int,
    ) -> float:
        if current_ply > stats.max_depth_reached:
            stats.max_depth_reached = current_ply

        # Terminal state check
        if board.is_game_over() or board.is_variant_end():
            return evaluate(board, perspective)

        # Depth cutoff
        if depth == 0:
            return evaluate(board, perspective)

        legal_moves = list(board.legal_moves)
        if not legal_moves:
            # Stalemate in Antichess is a win for the player whose turn it is!
            return evaluate(board, perspective)

        stats.nodes_expanded += 1
        stats.nodes_generated += len(legal_moves)

        if is_maximizing:
            max_eval = -INF
            for move in legal_moves:
                board.push(move)
                val = self._minimax(board, depth - 1, False, perspective, stats, current_ply + 1)
                board.pop()
                if val > max_eval:
                    max_eval = val
            return max_eval
        else:
            min_eval = INF
            for move in legal_moves:
                board.push(move)
                val = self._minimax(board, depth - 1, True, perspective, stats, current_ply + 1)
                board.pop()
                if val < min_eval:
                    min_eval = val
            return min_eval


class AlphaBetaAgent(BaseAgent):
    """
    Alpha-Beta Pruning Agent.
    
    Optimizes Minimax by keeping track of the best alternatives found so far
    (alpha for maximizing, beta for minimizing) and pruning branches that
    cannot possibly alter the final decision.
    """

    def __init__(self, name: str = "Alpha-Beta", depth: int = 5):
        super().__init__(name)
        self.depth = depth

    def get_move(self, board: chess.variant.AntichessBoard) -> tuple[chess.Move, SearchStats]:
        start_time = time.perf_counter()
        stats = SearchStats()

        legal_moves = list(board.legal_moves)
        if not legal_moves:
            raise ValueError("No legal moves available.")

        # If only one legal move exists (common due to forced captures), play immediately
        if len(legal_moves) == 1:
            stats.nodes_generated = 1
            stats.nodes_expanded = 1
            stats.max_depth_reached = 1
            stats.execution_time_ms = (time.perf_counter() - start_time) * 1000.0
            return legal_moves[0], stats

        perspective = board.turn
        best_score = -INF
        best_moves = []
        alpha = -INF
        beta = INF

        stats.nodes_expanded += 1
        stats.nodes_generated += len(legal_moves)

        # Optional move ordering: captures first (to trigger beta cutoffs faster)
        # Note: in Antichess, if captures exist, legal_moves already consists ONLY of captures.
        for move in legal_moves:
            board.push(move)
            score = self._alphabeta(
                board, self.depth - 1, alpha, beta, False, perspective, stats, 1
            )
            board.pop()

            if score > best_score:
                best_score = score
                best_moves = [move]
            elif score == best_score:
                best_moves.append(move)

            alpha = max(alpha, best_score)

        chosen_move = random.choice(best_moves) if best_moves else legal_moves[0]
        stats.execution_time_ms = (time.perf_counter() - start_time) * 1000.0
        return chosen_move, stats

    def _alphabeta(
        self,
        board: chess.variant.AntichessBoard,
        depth: int,
        alpha: float,
        beta: float,
        is_maximizing: bool,
        perspective: chess.Color,
        stats: SearchStats,
        current_ply: int,
    ) -> float:
        if current_ply > stats.max_depth_reached:
            stats.max_depth_reached = current_ply

        # Terminal state check
        if board.is_game_over() or board.is_variant_end():
            return evaluate(board, perspective)

        # Depth cutoff
        if depth == 0:
            return evaluate(board, perspective)

        legal_moves = list(board.legal_moves)
        if not legal_moves:
            # Stalemate in Antichess is a win for the player whose turn it is
            return evaluate(board, perspective)

        stats.nodes_expanded += 1

        if is_maximizing:
            max_eval = -INF
            for move in legal_moves:
                stats.nodes_generated += 1
                board.push(move)
                val = self._alphabeta(
                    board, depth - 1, alpha, beta, False, perspective, stats, current_ply + 1
                )
                board.pop()

                if val > max_eval:
                    max_eval = val
                alpha = max(alpha, val)

                # Pruning condition
                if beta <= alpha:
                    stats.pruning_count += 1
                    break

            return max_eval
        else:
            min_eval = INF
            for move in legal_moves:
                stats.nodes_generated += 1
                board.push(move)
                val = self._alphabeta(
                    board, depth - 1, alpha, beta, True, perspective, stats, current_ply + 1
                )
                board.pop()

                if val < min_eval:
                    min_eval = val
                beta = min(beta, val)

                # Pruning condition
                if beta <= alpha:
                    stats.pruning_count += 1
                    break

            return min_eval
