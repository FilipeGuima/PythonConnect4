# connect_four/backend/app/services/events.py

import uuid
from datetime import datetime
import json


def serialize_board(board):
    """Convert 2D board list → JSON string."""
    return json.dumps(board)


def serialize_legal_moves(legal_moves):
    """List[int] → JSON string."""
    return json.dumps(legal_moves)


def game_created_event(game_id: str, session_id: str, player1: str, player2: str):
    return {
        "eventId": str(uuid.uuid4()),
        "occurredAt": datetime.utcnow().isoformat(),
        "gameId": game_id,
        "sessionId": session_id,
        "player1": player1,
        "player2": player2
    }


def move_made_event(
        game_id: str,
        session_id: str,
        player_type: str,
        player_side: str,
        move_number: int,
        board,
        legal_moves
    ):
    return {
        "eventId": str(uuid.uuid4()),
        "occurredAt": datetime.utcnow().isoformat(),
        "gameId": game_id,
        "sessionId": session_id,
        "playerType": player_type,     # HUMAN / AI_EASY / AI_MEDIUM / AI_HARD
        "playerSide": player_side,     # A or B
        "moveNumber": move_number,
        "serializedBoard": serialize_board(board),
        "serializedLegalMoves": serialize_legal_moves(legal_moves)
    }
