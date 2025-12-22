
def create_game_created_event(session_id: str, game_id: str, player1_type: str, player2_type: str):
    return {
        "sessionId": session_id,
        "game": "Connect Four",  # Java expects game NAME, not gameId
        "player1": player1_type,
        "player2": player2_type
    }

def create_move_made_event(session_id: str,
                           player_type: str,
                           player_side: int,  # 1 or 2
                           move_number: int,
                           serialised_board: str,
                           serialised_legal_moves: str,
                           actual_move: int = None,
                           # AI_HARD shadow data
                           ai_hard_recommended_move: int = None,
                           ai_hard_confidence: float = None,
                           ai_hard_win_probability: float = None,
                           # AI_ML shadow data
                           ai_ml_recommended_move: int = None,
                           ai_ml_confidence: float = None,
                           ai_ml_win_probability: float = None):
    """
    Serialize serialised_board and legal moves to strings.
    player_side: 1 -> "A", 2 -> "B"

    Shadow AI fields (optional) - for comparing moves with AI recommendations:
    - actual_move: The move that was actually played
    - ai_hard_recommended_move: What AI_HARD (MCTS) would have played
    - ai_hard_confidence: AI_HARD's confidence (0-1)
    - ai_hard_win_probability: AI_HARD's win probability estimate (0-1)
    - ai_ml_recommended_move: What AI_ML would have played
    - ai_ml_confidence: AI_ML's confidence (0-1)
    - ai_ml_win_probability: AI_ML's win probability estimate (0-1)
    """
    event = {
        "sessionId": session_id,
        "playerType": player_type,
        "playerSide": "A" if player_side == 1 else "B",
        "moveNumber": move_number,
        "serializedBoard": serialised_board,
        "serializedLegalMoves": serialised_legal_moves if serialised_legal_moves is not None else ""
    }

    # Add actual move
    if actual_move is not None:
        event["actualMove"] = actual_move

    # Add AI_HARD shadow data
    if ai_hard_recommended_move is not None:
        event["aiHardRecommendedMove"] = ai_hard_recommended_move
    if ai_hard_confidence is not None:
        event["aiHardConfidence"] = ai_hard_confidence
    if ai_hard_win_probability is not None:
        event["aiHardWinProbability"] = ai_hard_win_probability

    # Add AI_ML shadow data
    if ai_ml_recommended_move is not None:
        event["aiMlRecommendedMove"] = ai_ml_recommended_move
    if ai_ml_confidence is not None:
        event["aiMlConfidence"] = ai_ml_confidence
    if ai_ml_win_probability is not None:
        event["aiMlWinProbability"] = ai_ml_win_probability

    return event

def create_game_result_event(session_id: str, game_result: str):
    return {
        "sessionId": session_id,
        "gameResult": game_result
    }