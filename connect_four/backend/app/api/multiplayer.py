from fastapi import WebSocket, WebSocketDisconnect, APIRouter
from connect_four.backend.app.services.multiplayer import multiplayer_manager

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
    except WebSocketDisconnect:
        # Remove player if disconnects
        del session.players[player_id]
        print(f"Player {player_id} disconnected from session {session_id}")
