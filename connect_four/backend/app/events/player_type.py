class InvalidPlayerType(Exception):
    pass


def convert_player_type(raw: str) -> str:
    """
    Convert flexible user input into one of the valid Java enum names:
        HUMAN, AI_EASY, AI_MEDIUM, AI_HARD, AI_ML
    """

    if not raw:
        raise InvalidPlayerType("Player type cannot be empty")

    normalized = raw.strip().lower()

    mapping = {
        "human": "HUMAN",

        "ai": "AI_EASY",          # Default fallback
        "easy": "AI_EASY",
        "ai_easy": "AI_EASY",
        "ai-easy": "AI_EASY",

        "medium": "AI_MEDIUM",
        "ai_medium": "AI_MEDIUM",
        "ai-medium": "AI_MEDIUM",

        "hard": "AI_HARD",
        "ai_hard": "AI_HARD",
        "ai-hard": "AI_HARD",

        "AI-ML" : "AI_ML",
        "ml": "AI_ML",
        "ai_ml": "AI_ML",
        "ai-ml": "AI_ML"
    }

    if normalized not in mapping:
        raise InvalidPlayerType(f"Unknown player type: {raw}")

    return mapping[normalized]
