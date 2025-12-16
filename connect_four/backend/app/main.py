from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pathlib import Path
from fastapi.staticfiles import StaticFiles

from connect_four.backend.app.api.games import router as games_router
from connect_four.backend.app.api import multiplayer
from connect_four.backend.app.api import lobby
from connect_four.backend.app.api import difficulty



app = FastAPI()

# CORS for local React frontend
origins = [
    "*",  # allow everything during development
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include REST API routes
app.include_router(games_router)
app.include_router(lobby.router)
app.include_router(difficulty.router)

# Include WebSocket/multiplayer routes
app.include_router(multiplayer.router)
frontend_path = Path(__file__).resolve().parent.parent.parent / "frontend"
# Optionally serve your vanilla frontend directly for testing
app.mount("/connect4", StaticFiles(directory=frontend_path), name="connect4")