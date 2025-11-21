from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from connect_four.backend.app.api.games import router as games_router
from connect_four.backend.app.services.rabbitmq_publisher import rabbitmq

app = FastAPI()

@app.on_event("startup")
def startup_event():
    try:
        rabbitmq._connect()
        print("RabbitMQ connected")
    except Exception as e:
        print("RabbitMQ NOT running:", e)

origins = [
    "http://localhost:3000",  # React/Vue/Next/etc
    "http://127.0.0.1:3000",
    "*",  # (optional) allow everything during development
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,     # Or ["*"] for dev
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(games_router)
