# connect_four/backend/app/api/lobby.py
from fastapi import APIRouter
from pydantic import BaseModel, field_validator
from typing import Union, Optional, Dict
from connect_four.backend.app.services.multiplayer import multiplayer_manager, send_to_player
from connect_four.backend.app.events.rabbitmq_publisher import rabbitmq_publisher
from connect_four.backend.app.events.dto import create_game_created_event
from connect_four.backend.app.events.player_type import convert_player_type, InvalidPlayerType
from connect_four.backend.app.services.ai_turn_manager import maybe_trigger_ai_turn
import asyncio

router = APIRouter(prefix="/game", tags=["game"])

JavaIdType = Union[str, Dict[str, str], None]


def extract_id(val: JavaIdType) -> Optional[str]:
    """Extract string ID from value that might be a Java Value Object serialization."""
    if val is None:
        return None
    if isinstance(val, dict):
        # Try common keys used by Java serialization for Value Objects
        return str(val.get("value") or val.get("id") or val.get("gameId") or
                   val.get("sessionId") or val.get("playerId") or next(iter(val.values())))
    return str(val)


class GameCreateRequest(BaseModel):
    sessionId: JavaIdType
    gameId: JavaIdType
    player1Id: JavaIdType = None
    player2Id: JavaIdType = None
    player1Type: str  # "human" or "AI"
    player2Type: str

    @field_validator('sessionId', 'gameId', 'player1Id', 'player2Id', mode='before')
    @classmethod
    def extract_id_value(cls, v: JavaIdType) -> Optional[str]:
        return extract_id(v)


@router.post("/create")
async def create_game(req: GameCreateRequest):
    print(f"[GAME_CREATE] Received request: sessionId={req.sessionId}, player1={req.player1Id}, player2={req.player2Id}")
    print(f"[GAME_CREATE] Player types: player1Type={req.player1Type}, player2Type={req.player2Type}")

    # Create session
    session = multiplayer_manager.get_session(req.sessionId)
    if not session:
        session = multiplayer_manager.create_session(req.sessionId)
        print(f"[GAME_CREATE] Created new session: {req.sessionId}")
    else:
        print(f"[GAME_CREATE] Using existing session: {req.sessionId}")

    session.add_player(req.player1Id, None, req.player1Type)
    session.player_types[req.player1Id] = req.player1Type

    session.add_player(req.player2Id, None, req.player2Type)
    session.player_types[req.player2Id] = req.player2Type

    session.current_turn_player = req.player1Id

    print(f"[GAME_CREATE] Session players after setup: {[(pid, p.player_type) for pid, p in session.players.items()]}")

    print("session created: ",req.sessionId)
    print("session saved: ",session.session_id)

    try:
        player1_type = convert_player_type(req.player1Type)
        player2_type = convert_player_type(req.player2Type)
    except InvalidPlayerType as e:
        return {"error": str(e)}


    # Create event payload for RabbitMQ
    event_payload = create_game_created_event(
        session_id=req.sessionId,
        game_id=req.gameId,
        player1_type=player1_type,
        player2_type=player2_type
    )

    # Publish event
    rabbitmq_publisher.publish_game_created(event_payload)

    if req.player1Type.startswith("AI") and req.player2Type.startswith("AI"):
        # Don’t block the HTTP request → let AI play asynchronously
        asyncio.create_task(maybe_trigger_ai_turn(session))

    player_ids = list(session.players.keys())
    current_player_side = 1 if session.current_turn_player == player_ids[0] else 2
    for pid, player in session.players.items():
        await send_to_player(player, {
            "action": "update",
            "board": session.engine.board.grid,
            "current_player": current_player_side,
            "winner": None,
            "player_ids": list(session.players.keys()),  # dynamic IDs
            "current_player_id": session.current_turn_player
        })

    return {
        "message": "Game created successfully",
        "sessionId": req.sessionId,
        "player1Id": req.player1Id,
        "player2Id": req.player2Id
    }
