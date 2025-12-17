from pip._internal import req


def create_game_created_event(session_id: str, game_name: str, player1_type: str, player2_type: str):
    return {
        "sessionId": session_id,
        "game": game_name,
        "player1": player1_type,   # must match Java PlayerType enum: HUMAN, AI
        "player2": player2_type
    }

def create_move_made_event(session_id: str,
                           player_type: str,
                           player_side: int,  # 1 or 2
                           move_number: int,
                           serialised_board: str,
                           serialised_legal_moves: str):
    """
    Serialize serialised_board and legal moves to strings.
    player_side: 1 -> "A", 2 -> "B"
    """
    return {
        "sessionId": session_id,
        "playerType": player_type,
        "playerSide": "A" if player_side == 1 else "B",
        "moveNumber": move_number,
        "serializedBoard": serialised_board,
        "serializedLegalMoves": serialised_legal_moves if serialised_legal_moves is not None else ""
    }

def create_game_result_event(session_id: str, game_result: str):
    return {
        "sessionId": session_id,
        "gameResult": game_result
    }