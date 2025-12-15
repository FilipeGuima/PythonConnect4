import argparse
import asyncio
import uuid
from aiohttp import ClientSession, ClientError

# python run_ai_games.py -n 20 -p1 AI_MEDIUM -p2 AI_HARD -c 10

API_URL = "http://localhost:8000/game/create"
DIFFICULTIES = ["AI_EASY", "AI_MEDIUM", "AI_HARD"]

async def create_game(session: ClientSession, session_id: str, player1_type: str, player2_type: str):
    payload = {
        "sessionId": session_id,
        "gameId" : "f2b3aaf4-6db0-4a94-9d82-123456789abc",
        "player1Id": "ai1",
        "player2Id": "ai2",
        "player1Type": player1_type,
        "player2Type": player2_type
    }
    try:
        async with session.post(API_URL, json=payload) as resp:
            resp.raise_for_status()
            data = await resp.json()
            print(f"✅ Game {session_id} created successfully: {data}")
    except ClientError as e:
        print(f"❌ Failed to create game {session_id}: {e}")
    except Exception as e:
        print(f"❌ Unexpected error for game {session_id}: {e}")

async def run_games(num_games: int, player1_type: str, player2_type: str, concurrency: int):
    semaphore = asyncio.Semaphore(concurrency)

    async with ClientSession() as session:
        async def sem_create_game():
            async with semaphore:
                session_id = str(uuid.uuid4())
                await create_game(session, session_id, player1_type, player2_type)

        tasks = [sem_create_game() for _ in range(num_games)]
        await asyncio.gather(*tasks)

def main():
    parser = argparse.ArgumentParser(description="Run multiple AI Connect 4 games")
    parser.add_argument("-n", "--num_games", type=int, required=True, help="Number of games to run")
    parser.add_argument("-p1", "--player1", choices=DIFFICULTIES, default="AI_EASY", help="Player 1 difficulty")
    parser.add_argument("-p2", "--player2", choices=DIFFICULTIES, default="AI_EASY", help="Player 2 difficulty")
    parser.add_argument("-c", "--concurrency", type=int, default=5, help="Number of concurrent game requests")
    args = parser.parse_args()

    print(f"Running {args.num_games} games: Player1={args.player1}, Player2={args.player2}, concurrency={args.concurrency}")
    asyncio.run(run_games(args.num_games, args.player1, args.player2, args.concurrency))

if __name__ == "__main__":
    main()
