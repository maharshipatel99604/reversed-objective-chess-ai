"""
Game session and state management for Reversed-Objective Chess.

Handles game initialization, turn alternation, human move validation,
AI response triggering, and terminal outcome resolution.
"""

import uuid
from typing import Optional, Dict
import chess
import chess.variant

from .engine.agents import (
    BaseAgent,
    RandomAgent,
    GreedySacrificeAgent,
    MinimaxAgent,
    AlphaBetaAgent,
)
from .engine.evaluation import count_pieces
from .models import GameStateResponse

AGENT_MAP = {
    "random": RandomAgent,
    "greedy": GreedySacrificeAgent,
    "minimax": MinimaxAgent,
    "alphabeta": AlphaBetaAgent,
}


def create_agent(agent_name: str, depth: Optional[int] = None) -> BaseAgent:
    """
    Factory to instantiate an agent by name with optional search depth.
    """
    agent_key = agent_name.lower().replace("-", "").replace("_", "")
    if "random" in agent_key:
        return RandomAgent()
    elif "greedy" in agent_key:
        return GreedySacrificeAgent()
    elif "alpha" in agent_key:
        d = depth if depth is not None else 5
        return AlphaBetaAgent(depth=d)
    elif "mini" in agent_key:
        d = depth if depth is not None else 4
        return MinimaxAgent(depth=d)
    else:
        # Default to Alpha-Beta
        return AlphaBetaAgent(depth=depth if depth is not None else 5)


class GameSession:
    """
    Represents an active game between a human player and an AI agent.
    """

    def __init__(self, agent: BaseAgent, human_color: chess.Color):
        self.board = chess.variant.AntichessBoard()
        self.agent = agent
        self.human_color = human_color
        self.move_history: list[str] = []
        self.last_move: Optional[str] = None
        self.last_ai_move: Optional[str] = None
        self.last_ai_stats: Optional[dict] = None


class GameManager:
    """
    In-memory manager for active game sessions.
    """

    def __init__(self):
        self.games: Dict[str, GameSession] = {}

    def create_game(
        self, agent_name: str = "alphabeta", human_color: str = "white", depth: Optional[int] = None
    ) -> GameStateResponse:
        """
        Create a new game session. If human chooses Black, AI moves first as White.
        """
        game_id = str(uuid.uuid4())
        is_human_white = human_color.lower() != "black"
        h_color = chess.WHITE if is_human_white else chess.BLACK

        agent = create_agent(agent_name, depth)
        session = GameSession(agent=agent, human_color=h_color)
        self.games[game_id] = session

        message = f"New game started against {agent.name}. "

        # If human is Black, AI (White) moves immediately
        if session.human_color == chess.BLACK:
            ai_move, stats = session.agent.get_move(session.board)
            move_uci = ai_move.uci()
            session.board.push(ai_move)
            session.move_history.append(move_uci)
            session.last_move = move_uci
            session.last_ai_move = move_uci
            session.last_ai_stats = stats.to_dict()
            message += f"AI played {move_uci} as White. Your turn as Black!"
        else:
            message += "You are White. Your turn!"

        return self._build_response(game_id, session, message)

    def get_session(self, game_id: str) -> Optional[GameSession]:
        return self.games.get(game_id)

    def make_human_move(self, game_id: str, move_uci: str) -> GameStateResponse:
        """
        Validate and execute human move, then execute AI response if game is ongoing.
        """
        session = self.get_session(game_id)
        if not session:
            raise KeyError(f"Game ID '{game_id}' not found.")

        if self._is_game_over(session.board):
            return self._build_response(game_id, session, "Game is already over.")

        # Check turn
        if session.board.turn != session.human_color:
            raise ValueError("It is not human player's turn.")

        # Validate UCI string and legality
        try:
            move = chess.Move.from_uci(move_uci)
        except Exception as e:
            raise ValueError(f"Invalid UCI move format '{move_uci}': {e}")

        if move not in session.board.legal_moves:
            raise ValueError(f"Move '{move_uci}' is illegal in current Antichess position.")

        # Execute human move
        session.board.push(move)
        session.move_history.append(move_uci)
        session.last_move = move_uci

        # Check if human move ended the game
        if self._is_game_over(session.board):
            winner = self._determine_winner(session.board)
            win_msg = "Game over! "
            if winner == ("white" if session.human_color == chess.WHITE else "black"):
                win_msg += "Congratulations, you won!"
            elif winner == "draw":
                win_msg += "Game ended in a draw."
            else:
                win_msg += "AI won the game."
            return self._build_response(game_id, session, win_msg)

        # Trigger AI move
        ai_move, stats = session.agent.get_move(session.board)
        ai_uci = ai_move.uci()
        session.board.push(ai_move)
        session.move_history.append(ai_uci)
        session.last_move = ai_uci
        session.last_ai_move = ai_uci
        session.last_ai_stats = stats.to_dict()

        # Check if AI move ended the game
        if self._is_game_over(session.board):
            winner = self._determine_winner(session.board)
            win_msg = f"AI played {ai_uci}. Game over! "
            if winner == ("white" if session.human_color == chess.WHITE else "black"):
                win_msg += "Congratulations, you won!"
            elif winner == "draw":
                win_msg += "Game ended in a draw."
            else:
                win_msg += "AI won the game."
            return self._build_response(game_id, session, win_msg)

        return self._build_response(
            game_id, session, f"AI played {ai_uci}. Your turn!"
        )

    def get_state(self, game_id: str) -> GameStateResponse:
        session = self.get_session(game_id)
        if not session:
            raise KeyError(f"Game ID '{game_id}' not found.")
        return self._build_response(game_id, session)

    def _is_game_over(self, board: chess.variant.AntichessBoard) -> bool:
        """
        Check if board reached a terminal Antichess state.
        """
        if count_pieces(board, chess.WHITE) == 0 or count_pieces(board, chess.BLACK) == 0:
            return True
        return board.is_game_over() or board.is_variant_end()

    def _determine_winner(self, board: chess.variant.AntichessBoard) -> Optional[str]:
        """
        Resolve the winner under Antichess rules:
        - 0 pieces for White -> White wins
        - 0 pieces for Black -> Black wins
        - Stalemate -> player whose turn it is wins
        - Variant win -> current turn wins
        """
        if count_pieces(board, chess.WHITE) == 0:
            return "white"
        if count_pieces(board, chess.BLACK) == 0:
            return "black"

        outcome = board.outcome(claim_draw=True)
        if outcome:
            if outcome.winner == chess.WHITE:
                return "white"
            elif outcome.winner == chess.BLACK:
                return "black"
            else:
                return "draw"

        if board.is_variant_win():
            return "white" if board.turn == chess.WHITE else "black"

        if board.is_stalemate():
            return "white" if board.turn == chess.WHITE else "black"

        return None

    def _build_response(
        self, game_id: str, session: GameSession, message: str = ""
    ) -> GameStateResponse:
        board = session.board
        game_over = self._is_game_over(board)
        winner = self._determine_winner(board) if game_over else None

        legal_moves_uci = [m.uci() for m in board.legal_moves]

        return GameStateResponse(
            game_id=game_id,
            fen=board.fen(),
            turn="white" if board.turn == chess.WHITE else "black",
            legal_moves=legal_moves_uci,
            last_move=session.last_move,
            ai_move=session.last_ai_move,
            ai_stats=session.last_ai_stats,
            game_over=game_over,
            winner=winner,
            move_history=session.move_history,
            message=message,
        )
