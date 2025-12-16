import httpx

AI_SERVICE_URL = "http://localhost:8080/api/gameplay/ai-move"
ML_SERVICE_URL = "http://localhost:8080/api/gameplay/ai-move"

async def request_ai_move(ai_request: dict) -> dict:
    ai_type = ai_request["AiType"]

    if ai_type == "AI_ML":
        url = ML_SERVICE_URL
    else:
        url = AI_SERVICE_URL

    timeout = httpx.Timeout(30.0, connect=10.0)  # 30s read timeout, 10s connect timeout
    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.post(url, json=ai_request)
            response.raise_for_status()
            return response.json()

    except Exception as e:
        print(e)
        # Fallback to MCTS if ML fails
        # if ai_type == "AI_ML":
        #     async with httpx.AsyncClient(timeout=timeout) as client:
        #         response = await client.post(AI_SERVICE_URL, json=ai_request)
        #         response.raise_for_status()
        #         return response.json()
        # raise