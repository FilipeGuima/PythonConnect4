import asyncio
from connect_four.backend.app.services.ai_service import request_ai_move, query_shadow_ai
from connect_four.backend.app.events.dto import create_move_made_event, create_game_result_event
from connect_four.backend.app.events.rabbitmq_publisher import rabbitmq_publisher
from connect_four.backend.app.services.multiplayer import send_to_player


async def maybe_trigger_ai_turn(session):
    """
    Called after every move. If the next player is AI, request a move
    and automatically apply it.
    """
    current_pid = session.current_turn_player
    player_type = session.get_player_type(current_pid)

    print(f"[AI_TURN] Checking if AI turn needed: player={current_pid}, type={player_type}")
    print(f"[AI_TURN] All players: {[(pid, p.player_type) for pid, p in session.players.items()]}")

    # Only continue if it's an AI
    if not player_type.startswith("AI"):
        print(f"[AI_TURN] Not an AI player, skipping")
        return

    # Do NOT do AI moves if game ended
    if session.engine.winner is not None:
        print(f"[AI_TURN] Game already ended, skipping")
        return

    print(f"[AI_TURN] Triggering AI move for {current_pid}")
    legal_moves_list = session.engine.get_legal_moves()
    serialised_legal_moves = ",".join(str(c) for c in legal_moves_list)

    # Capture board state BEFORE the AI move for shadow AI query
    board_before_move = session.engine.board.serialise()
    legal_moves_before = serialised_legal_moves
    move_count_before = session.engine.get_move_count()

    # Build AI request (uses board BEFORE move)
    ai_request = {
        "sessionId": session.session_id,
        "moveNumber": move_count_before,
        "AiType": player_type,  # e.g. "AI_EASY"
        "gameState": board_before_move,
        "legalMoves": legal_moves_before
    }

    # Small delay to prevent event loop starvation
    await asyncio.sleep(0.05)

    # Request AI move
    ai_response = await request_ai_move(ai_request)
    ai_move = int(ai_response["recommendedMove"])
    ai_confidence = ai_response.get("confidence")
    ai_win_probability = ai_response.get("winProbability")

    # Apply AI move
    session.engine.make_move(ai_move)

    # Prepare serialised state AFTER the move for event storage
    serialised_board = session.engine.board.serialise()
    legal_moves_list = session.engine.get_legal_moves()
    serialised_legal_moves = ",".join(str(c) for c in legal_moves_list)
    move_count_after = session.engine.get_move_count()

    first_player_id = next(iter(session.players.keys()))
    player_side = 1 if current_pid == first_player_id else 2

    # Query shadow AI in background (non-blocking) - publish event async
    # Shadow AI uses board BEFORE move to answer "what would AI have done here?"
    async def publish_ai_move_event():
        try:
            shadow_ai_data = await query_shadow_ai(
                session_id=session.session_id,
                board_state=board_before_move,  # Use board BEFORE move
                legal_moves=legal_moves_before,
                move_number=move_count_before,
                current_player_type=player_type
            )
        except Exception as e:
            print(f"[SHADOW_AI] Error querying shadow AI for AI turn: {e}")
            shadow_ai_data = {}

        # Only store SHADOW data - don't store the actual playing AI's data
        # The actual move is already in actual_move field
        if player_type == "AI_ML":
            # AI_ML is playing, only store AI_HARD shadow data
            ai_hard_recommended = shadow_ai_data.get("aiHardRecommendedMove")
            ai_hard_conf = shadow_ai_data.get("aiHardConfidence")
            ai_hard_win_prob = shadow_ai_data.get("aiHardWinProbability")
            # Don't store AI_ML data - it's the actual player, not shadow
            ai_ml_recommended = None
            ai_ml_conf = None
            ai_ml_win_prob = None
        else:
            # MCTS AI is playing, only store AI_ML shadow data
            # Don't store AI_HARD data - it's the actual player, not shadow
            ai_hard_recommended = None
            ai_hard_conf = None
            ai_hard_win_prob = None
            ai_ml_recommended = shadow_ai_data.get("aiMlRecommendedMove")
            ai_ml_conf = shadow_ai_data.get("aiMlConfidence")
            ai_ml_win_prob = shadow_ai_data.get("aiMlWinProbability")

        # Event stores board state AFTER the move (for replay display)
        move_event_payload = create_move_made_event(
            session_id=session.session_id,
            player_type=player_type,
            player_side=player_side,
            move_number=move_count_after,
            serialised_board=serialised_board,
            serialised_legal_moves=serialised_legal_moves,
            actual_move=ai_move,
            ai_hard_recommended_move=ai_hard_recommended,
            ai_hard_confidence=ai_hard_conf,
            ai_hard_win_probability=ai_hard_win_prob,
            ai_ml_recommended_move=ai_ml_recommended,
            ai_ml_confidence=ai_ml_conf,
            ai_ml_win_probability=ai_ml_win_prob
        )
        print(f"Publishing AI MoveMadeEvent: {move_event_payload}")
        rabbitmq_publisher.publish_move_made(move_event_payload)

    # Start background task for event publishing (non-blocking)
    asyncio.create_task(publish_ai_move_event())

    # Evaluate board
    winner = session.engine.winner
    winner_val = None

    if isinstance(winner, dict):
        winner_val = winner.get("player")

    # Publish GameResultEvent if game ended
    if winner is not None or len(session.engine.get_legal_moves()) == 0:
        if winner is None:
            game_result = "DRAW"
        else:
            game_result = "A" if winner_val == 1 else "B"

        game_result_payload = create_game_result_event(
            session_id=session.session_id,
            game_result=game_result
        )
        print(f"Publishing GameResultEvent: {game_result_payload}")
        rabbitmq_publisher.publish_game_result(game_result_payload)

    # Switch turn (only if not ended)
    if winner is None:
        for pid in session.players:
            if pid != current_pid:
                session.current_turn_player = pid

    player_ids = list(session.players.keys())
    current_player_side = 1 if session.current_turn_player == player_ids[0] else 2

    # Broadcast game state after AI move
    for pid, player in session.players.items():
        await send_to_player(player, {
            "action": "update",
            "board": session.engine.board.grid,
            "current_player": current_player_side,
            "winner": winner_val,
            "player_ids": list(session.players.keys()),
            "current_player_id": session.current_turn_player
        })

    # Stop recursion if game ended
    if winner is not None or len(session.engine.get_legal_moves()) == 0:
        return

    # Recursively allow consecutive AI turns
    await maybe_trigger_ai_turn(session)
