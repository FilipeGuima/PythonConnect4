import httpx
import asyncio

# AI Player service (MCTS-based) - runs on port 8081
AI_SERVICE_URL = "http://localhost:8081/ai/aiMove"

ML_SERVICE_URL = "http://localhost:8082/predict-best-move"

# Shadow AI types to query for comparison
SHADOW_AI_TYPES = ["AI_HARD", "AI_ML"]


async def request_ai_move(ai_request: dict) -> dict:
    ai_type = ai_request["AiType"]

    if ai_type == "AI_ML":
        url = ML_SERVICE_URL
    else:
        url = AI_SERVICE_URL

    timeout = httpx.Timeout(30.0, connect=10.0)  # 30s read timeout, 10s connect timeout
    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.post(url, json=ai_request)
            response.raise_for_status()
            return response.json()

    except Exception as e:
        # Fallback to MCTS if ML fails
        if ai_type == "AI_ML":
            async with httpx.AsyncClient(timeout=timeout) as client:
                response = await client.post(AI_SERVICE_URL, json=ai_request)
                response.raise_for_status()
                return response.json()
        raise


async def _query_single_ai(session_id: str,
                           board_state: str,
                           legal_moves: str,
                           move_number: int,
                           ai_type: str) -> dict:
    """Query a single AI type for its move recommendation."""
    ai_request = {
        "sessionId": session_id,
        "moveNumber": move_number,
        "AiType": ai_type,
        "gameState": board_state,
        "legalMoves": legal_moves
    }

    timeout = httpx.Timeout(10.0, connect=5.0)

    try:
        if ai_type == "AI_ML":
            url = ML_SERVICE_URL
        else:
            url = AI_SERVICE_URL

        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.post(url, json=ai_request)
            response.raise_for_status()
            result = response.json()

            print(f"[SHADOW_AI] Raw response from {ai_type}: {result}")

            # Handle different field names from different AI services:
            # - ML service uses 'confidence'
            # - MCTS service uses 'confidenceScore' (aliased)
            confidence_value = result.get("confidence") or result.get("confidenceScore")
            win_prob_value = result.get("winProbability") or result.get("heuristicScore")

            return {
                "recommendedMove": int(result.get("recommendedMove", -1)),
                "confidence": float(confidence_value) if confidence_value is not None else None,
                "winProbability": float(win_prob_value) if win_prob_value is not None else None,
                "aiType": ai_type
            }
    except Exception as e:
        print(f"[SHADOW_AI] Failed to query {ai_type}: {e}")
        return {
            "recommendedMove": None,
            "confidence": None,
            "winProbability": None,
            "aiType": ai_type,
            "error": str(e)
        }


async def query_shadow_ai(session_id: str,
                          board_state: str,
                          legal_moves: str,
                          move_number: int,
                          current_player_type: str = None) -> dict:
    """
    Query AI(s) for move recommendations WITHOUT executing the move.
    Used for "shadow mode" analysis to compare human/AI moves with other AI recommendations.

    If current_player_type is:
    - HUMAN: Query both AI_HARD and AI_ML
    - AI_HARD (or other MCTS): Query only AI_ML
    - AI_ML: Query only AI_HARD

    Returns:
        dict with keys:
        - aiHardRecommendedMove: int - what AI_HARD would play
        - aiHardConfidence: float - AI_HARD's confidence
        - aiHardWinProbability: float - AI_HARD's win probability
        - aiMlRecommendedMove: int - what AI_ML would play
        - aiMlConfidence: float - AI_ML's confidence
        - aiMlWinProbability: float - AI_ML's win probability
    """
    result = {
        "aiHardRecommendedMove": None,
        "aiHardConfidence": None,
        "aiHardWinProbability": None,
        "aiMlRecommendedMove": None,
        "aiMlConfidence": None,
        "aiMlWinProbability": None,
    }

    # Determine which AI types to query based on current player
    types_to_query = []

    if current_player_type == "AI_ML":
        # AI_ML is playing, only query AI_HARD for comparison
        types_to_query = ["AI_HARD"]
    elif current_player_type and current_player_type.startswith("AI"):
        # Other AI (MCTS-based) is playing, only query AI_ML for comparison
        types_to_query = ["AI_ML"]
    else:
        # Human is playing, query both for full comparison
        types_to_query = ["AI_HARD", "AI_ML"]

    # Query all required AI types in parallel
    tasks = [
        _query_single_ai(session_id, board_state, legal_moves, move_number, ai_type)
        for ai_type in types_to_query
    ]

    responses = await asyncio.gather(*tasks, return_exceptions=True)

    for response in responses:
        if isinstance(response, Exception):
            print(f"[SHADOW_AI] Query failed with exception: {response}")
            continue

        ai_type = response.get("aiType")
        if ai_type == "AI_HARD":
            result["aiHardRecommendedMove"] = response.get("recommendedMove")
            result["aiHardConfidence"] = response.get("confidence")
            result["aiHardWinProbability"] = response.get("winProbability")
        elif ai_type == "AI_ML":
            result["aiMlRecommendedMove"] = response.get("recommendedMove")
            result["aiMlConfidence"] = response.get("confidence")
            result["aiMlWinProbability"] = response.get("winProbability")

    print(f"[SHADOW_AI] Analysis for player {current_player_type}: {result}")
    return result

