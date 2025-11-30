from fastapi import WebSocket, WebSocketDisconnect, APIRouter

from connect_four.backend.app.events.dto import create_move_made_event
from connect_four.backend.app.services.multiplayer import multiplayer_manager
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
                player_type = session.get_player_type(player_id)  # implement this
                    # Serialise legal moves for AI player (or empty if human)
                serialised_board = session.engine.board.serialise()
                legal_moves_list = session.engine.get_legal_moves()  # e.g., [0, 2, 3, 5]
                serialised_legal_moves = ",".join(str(c) for c in legal_moves_list)  # "0,2,3,5"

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
                # Switch turn
                if winner is None:
                    # switch to other player
                    for pid in session.players:
                        if pid != player_id:
                            session.current_turn_player = pid

                # Broadcast new state to all players
                for pid, player in session.players.items():
                    await player.websocket.send_json({
                        "action": "update",
                        "board": session.engine.board.grid,
                        "current_player": 1 if session.current_turn_player == "player1" else 2,
                        "winner": winner
                    })

                await maybe_trigger_ai_turn(session)

    except WebSocketDisconnect:
        # Remove player if disconnects
        del session.players[player_id]
        print(f"Player {player_id} disconnected from session {session_id}")
