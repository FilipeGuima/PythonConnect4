import asyncio
from connect_four.backend.app.services.ai_service import request_ai_move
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

    # Only continue if it's an AI
    if not player_type.startswith("AI"):
        return

    # Do NOT do AI moves if game ended
    if session.engine.winner is not None:
        return

    legal_moves_list = session.engine.get_legal_moves()
    serialised_legal_moves = ",".join(str(c) for c in legal_moves_list)

    # Build AI request
    ai_request = {
        "sessionId": session.session_id,
        "moveNumber": session.engine.get_move_count(),
        "AiType": player_type,  # e.g. "AI_EASY"
        "gameState": session.engine.board.serialise(),
        "legalMoves": serialised_legal_moves
    }

    # Prevent event loop starvation
    await asyncio.sleep(0.25)

    # Request AI move
    ai_response = await request_ai_move(ai_request)
    ai_move = int(ai_response["recommendedMove"])

    #if (ai_response["winProbability"]):

    # Apply AI move
    session.engine.make_move(ai_move)

    # Prepare serialised state for event + next AI
    serialised_board = session.engine.board.serialise()
    legal_moves_list = session.engine.get_legal_moves()
    serialised_legal_moves = ",".join(str(c) for c in legal_moves_list)

    first_player_id = next(iter(session.players.keys()))

    # Determine sides
    player_side = 1 if current_pid == first_player_id else 2

    # Publish MoveMadeEvent for AI move
    move_event_payload = create_move_made_event(
        session_id=session.session_id,
        player_type=player_type,
        player_side=player_side,
        move_number=session.engine.get_move_count(),
        serialised_board=serialised_board,
        serialised_legal_moves=serialised_legal_moves
    )

    print(f"Publishing AI MoveMadeEvent: {move_event_payload}")
    rabbitmq_publisher.publish_move_made(move_event_payload)

    # Evaluate board
    winner = session.engine.winner
    winner_val = None

    if isinstance(winner, dict):
        winner_val = winner.get("player")

    # --- publish GameResultEvent if game ended ---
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
    # ------------------------------------------------------------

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
            "player_ids": list(session.players.keys()),  # dynamic IDs
            "current_player_id": session.current_turn_player
        })

    # Stop recursion if game ended
    if winner is not None or len(session.engine.get_legal_moves()) == 0:
        return

    # Recursively allow consecutive AI turns
    await maybe_trigger_ai_turn(session)
