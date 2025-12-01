from fastapi import WebSocket, WebSocketDisconnect, APIRouter

from connect_four.backend.app.events.dto import create_move_made_event, create_game_result_event
from connect_four.backend.app.services.multiplayer import multiplayer_manager, send_to_player
from connect_four.backend.app.events.rabbitmq_publisher import rabbitmq_publisher
from connect_four.backend.app.services.ai_turn_manager import maybe_trigger_ai_turn


router = APIRouter(prefix="/ws", tags=["WebSocket"])


@router.websocket("/connect4/{session_id}/{player_id}")
async def websocket_endpoint(websocket: WebSocket, session_id: str, player_id: str):
    await websocket.accept()

    # Create session if not exists
    session = multiplayer_manager.get_session(session_id)
    if session is None:
        session = multiplayer_manager.create_session(session_id)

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

                # Determine player side
                player_side = 1 if player_id == "player1" else 2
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

                # Check for winner
                winner = session.engine.winner

                # If the game ended, publish the GameResultEvent
                if winner is not None or len(session.engine.get_legal_moves()) == 0:
                    if winner is None:
                        game_result = "DRAW"
                    else:
                        game_result = "A" if winner == 1 else "B"

                    game_result_payload = create_game_result_event(
                        session_id=session.session_id,
                        game_result=game_result
                    )

                    print(f"Publishing GameResultEvent: {game_result_payload}")
                    rabbitmq_publisher.publish_game_result(game_result_payload)

                # Switch turn if no winner
                if winner is None:
                    for pid in session.players:
                        if pid != player_id:
                            session.current_turn_player = pid

                # Broadcast new state ONLY to human players
                for pid, player in session.players.items():
                    await send_to_player(player, {
                        "action": "update",
                        "board": session.engine.board.grid,
                        "current_player": 1 if session.current_turn_player == "player1" else 2,
                        "winner": winner
                    })

                # If next player is an AI → let AI manager act
                await maybe_trigger_ai_turn(session)

    except WebSocketDisconnect:
        # Remove player if disconnects
        if player_id in session.players:
            del session.players[player_id]
        print(f"Player {player_id} disconnected from session {session_id}")
