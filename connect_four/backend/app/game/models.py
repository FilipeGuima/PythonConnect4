from dataclasses import dataclass
from typing import Optional, List

@dataclass
class GameState:
    board: List[List[int]]
    current_player: int
    winner: Optional[int]
