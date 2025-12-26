import asyncio
from fastapi import WebSocket, WebSocketDisconnect, APIRouter

from connect_four.backend.app.events.dto import create_move_made_event, create_game_result_event
from connect_four.backend.app.services.multiplayer import multiplayer_manager, send_to_player
from connect_four.backend.app.events.rabbitmq_publisher import rabbitmq_publisher
from connect_four.backend.app.services.ai_turn_manager import maybe_trigger_ai_turn
from connect_four.backend.app.services.achievement_service import achievement_service
from connect_four.backend.app.services.win_probability_service import fetch_win_probability


async def update_win_probability_cache(session, move_number: int):
    try:
        win_prob_data = None
        last_move_number = -1
        for attempt in range(5):
            await asyncio.sleep(0.3)
            win_prob_data = await fetch_win_probability(session.session_id)
            if win_prob_data:
                fetched_move = win_prob_data.get("moveNumber", -1)
                if fetched_move >= move_number:
                    break
                last_move_number = fetched_move
                win_prob_data = None
        if win_prob_data:
            p1 = win_prob_data.get("player1WinProbability")
            p2 = win_prob_data.get("player2WinProbability")
            updated = False
            if p1 is not None:
                session.cached_player1_win_prob = p1
                updated = True
            if p2 is not None:
                session.cached_player2_win_prob = p2
                updated = True

            if updated:
                for pid, player in session.players.items():
                    await send_to_player(player, {
                        "action": "win_probability_update",
                        "player1_win_probability": session.cached_player1_win_prob,
                        "player2_win_probability": session.cached_player2_win_prob
                    })
    except Exception as e:
        print(f"Background win probability fetch failed: {e}")

router = APIRouter(prefix="/ws", tags=["WebSocket"])


@router.websocket("/connect4/{session_id}/{player_id}")
async def websocket_endpoint(websocket: WebSocket, session_id: str, player_id: str):
    await websocket.accept()

    session = multiplayer_manager.get_session(session_id)

    # Add human player with websocket
    session.add_player(player_id, websocket)

    try:
        while True:
            data = await websocket.receive_json()
            action = data.get("action")

            if action == "move":
                column = data.get("column")

                # Only allow move if it's this player's turn
                if session.current_turn_player != player_id:
                    await websocket.send_json({"error": "Not your turn"})
                    continue

                # Make move in engine
                try:
                    row = session.engine.make_move(column)
                except ValueError as e:
                    await websocket.send_json({"error": str(e)})
                    continue

                # Determine sides & ids
                player_ids = list(session.players.keys())  # Always two players
                player_side = 1 if player_id == player_ids[0] else 2
                player_type = session.get_player_type(player_id)

                # Serialise legal moves for AI
                serialised_board = session.engine.board.serialise()
                serialised_legal_moves = ",".join(str(c) for c in session.engine.get_legal_moves())

                # RabbitMQ event publishing
                move_event_payload = create_move_made_event(
                    session_id=session.session_id,
                    player_type=player_type,
                    player_side=player_side,
                    move_number=session.engine.get_move_count(),
                    serialised_board=serialised_board,
                    serialised_legal_moves=serialised_legal_moves
                )
                print(f"Publishing MoveMadeEvent: {move_event_payload}")
                rabbitmq_publisher.publish_move_made(move_event_payload)

                # Check for winner (engine.winner may be int 1/2 or 0 for draw)
                winner = session.engine.winner
                winner_val = None
                win_type = None

                # If there is a winner (1 or 2), try to determine direction using engine helpers.

                if isinstance(winner, dict):
                    winner_val = winner.get("player")
                    win_type = winner.get("win_type")
                    # Try to detect win direction using internal engine methods.
                    # We use row and column from the move we just made and the winning player number.
                    try:
                        if session.engine._check_dir(row, column, winner_val, 0, 1):
                            win_type = "HORIZONTAL"
                        elif session.engine._check_dir(row, column, winner_val, 1, 0):
                            win_type = "VERTICAL"
                        elif session.engine._check_dir(row, column, winner_val, 1, 1) or session.engine._check_dir(row, column, winner_val, 1, -1):
                            win_type = "DIAGONAL"
                        else:
                            win_type = None
                    except Exception:
                        # If engine internals change, fail gracefully without win_type.
                        win_type = None

                    # Map winning side (1/2) -> player id
                    winner_player_id = player_ids[winner_val - 1]
                    move_count = session.engine.get_move_count()

                    # --- ACHIEVEMENT UNLOCK LOGIC ---
                    # helper to unlock and notify if unlocked
                    async def _try_unlock_and_notify(player_id_arg, achievement_id_arg):
                        print(f"[ACH] Checking unlock for player={player_id_arg} ach={achievement_id_arg}")
                        result = achievement_service.unlock(
                            player_id=player_id_arg,
                            achievement_id=achievement_id_arg
                        )
                        # some services may return sync result or coroutine; handle both
                        if hasattr(result, "__await__"):
                            result = await result

                        if result and getattr(result, "unlocked", False):
                            # send to the player (only sends if websocket exists)
                            player = session.players.get(player_id_arg)
                            if player and player.websocket:
                                await player.websocket.send_json({
                                "action": "achievement_unlocked",
                                "achievement_id": result.id,
                                "name": result.name,
                                "description": result.description
                            })

                    await _try_unlock_and_notify(winner_player_id, "00000000-0000-0000-0000-000000000011")

                    # 2) Directional wins
                    if win_type == "VERTICAL":
                        await _try_unlock_and_notify(winner_player_id, "00000000-0000-0000-0000-000000000012")
                    if win_type == "DIAGONAL":
                        await _try_unlock_and_notify(winner_player_id, "00000000-0000-0000-0000-000000000013")
                    if win_type == "HORIZONTAL":
                        await _try_unlock_and_notify(winner_player_id, "00000000-0000-0000-0000-000000000014")

                    # 3) Speedster
                    if move_count < 10:
                        await _try_unlock_and_notify(winner_player_id, "00000000-0000-0000-0000-000000000015")

                    # 4) Late Game Legend
                    if move_count >= 38:
                        await _try_unlock_and_notify(winner_player_id, "00000000-0000-0000-0000-000000000016")
                    # --- END ACHIEVEMENT LOGIC ---

                # If the game ended, publish the GameResultEvent
                if winner_val is not None or len(session.engine.get_legal_moves()) == 0:
                    if winner_val is None:
                        game_result = "DRAW"
                    else:
                        # winner_val == 0 -> draw
                        if winner_val == 0:
                            game_result = "DRAW"
                        else:
                            # map 1 -> A, 2 -> B
                            game_result = "A" if winner_val == 1 else "B"

                    game_result_payload = create_game_result_event(
                        session_id=session.session_id,
                        game_result=game_result
                    )

                    print(f"Publishing GameResultEvent: {game_result_payload}")
                    rabbitmq_publisher.publish_game_result(game_result_payload)



                # Switch turn if no winner
                if winner_val is None:
                    current_index = player_ids.index(session.current_turn_player)
                    next_index = (current_index + 1) % len(player_ids)
                    session.current_turn_player = player_ids[next_index]

                # Broadcast new state to human players
                current_player_side = 1 if session.current_turn_player == player_ids[0] else 2

                # Fire background task to fetch and cache win probability (non-blocking)
                current_move_number = session.engine.get_move_count()
                asyncio.create_task(update_win_probability_cache(session, current_move_number))

                # Use cached win probability values (persists between updates)
                player1_win_prob = session.cached_player1_win_prob
                player2_win_prob = session.cached_player2_win_prob

                for pid, player in session.players.items():
                    await send_to_player(player, {
                        "action": "update",
                        "board": session.engine.board.grid,
                        "current_player": current_player_side,
                        # broadcast numeric winner (1/2) or 0 for draw or None
                        "winner": winner_val,
                        "player_ids": list(session.players.keys()),  # dynamic IDs
                        "current_player_id": session.current_turn_player,
                        "player1_win_probability": player1_win_prob,
                        "player2_win_probability": player2_win_prob
                    })

                # for dynamic difficulty adjustment
                if session.dynamic_difficulty:
                    real_player_exists = None
                    ai_player_id = None
                    ai_difficulty = None
                    for key, value in session.players.items():
                        if value.player_type == "HUMAN":
                            real_player_exists = True
                        if value.player_type == "AI_HARD" or value.player_type == "AI_MEDIUM":
                            ai_player_id = key
                            ai_difficulty = value.player_type

                    if real_player_exists and ai_difficulty is not None:
                        if ai_difficulty == "AI_HARD" and session.engine.get_move_count() > 18:
                            session.players[ai_player_id].player_type = "AI_MEDIUM"
                        if ai_difficulty == "AI_MEDIUM" and session.engine.get_move_count() > 24:
                            session.players[ai_player_id].player_type = "AI_EASY"

                # If next player is an AI → let AI manager act
                await maybe_trigger_ai_turn(session)

    except WebSocketDisconnect:
        # Remove player if disconnects
        if player_id in session.players:
            del session.players[player_id]
        print(f"Player {player_id} disconnected from session {session_id}")
