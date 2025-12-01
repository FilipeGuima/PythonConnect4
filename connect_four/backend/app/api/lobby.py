# connect_four/backend/app/api/lobby.py
from fastapi import APIRouter
from pydantic import BaseModel
from connect_four.backend.app.services.multiplayer import multiplayer_manager
from connect_four.backend.app.events.rabbitmq_publisher import rabbitmq_publisher
from connect_four.backend.app.events.dto import create_game_created_event
from connect_four.backend.app.events.player_type import convert_player_type, InvalidPlayerType
import uuid

router = APIRouter(prefix="/lobby", tags=["Lobby"])


class GameCreateRequest(BaseModel):
    sessionId: str
    player1Id: str | None = None
    player2Id: str | None = None
    player1Type: str  # "human" or "AI"
    player2Type: str


@router.post("/create-game")
async def create_game(req: GameCreateRequest):
    # Create session
    session = multiplayer_manager.get_session(req.sessionId)
    if not session:
        session = multiplayer_manager.create_session(req.sessionId)

    session.add_player(req.player1Id, None, req.player1Type)
    session.player_types[req.player1Id] = req.player1Type

    session.add_player(req.player2Id, None, req.player2Type)
    session.player_types[req.player2Id] = req.player2Type

    try:
        player1_type = convert_player_type(req.player1Type)
        player2_type = convert_player_type(req.player2Type)
    except InvalidPlayerType as e:
        return {"error": str(e)}


    # Create event payload for RabbitMQ
    event_payload = create_game_created_event(
        session_id=req.sessionId,
        player1_type=player1_type,
        player2_type=player2_type
    )

    # Publish event
    rabbitmq_publisher.publish_game_created(event_payload)

    return {
        "message": "Game created successfully",
        "sessionId": req.sessionId,
        "player1Id": req.player1Id,
        "player2Id": req.player2Id
    }
