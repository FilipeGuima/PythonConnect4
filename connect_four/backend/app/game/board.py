class Board:
    ROWS = 6
    COLS = 7

    def __init__(self):
        self.grid = [[0] * self.COLS for _ in range(self.ROWS)]

    def is_valid_column(self, col: int) -> bool:
        return 0 <= col < self.COLS and self.grid[0][col] == 0

    def drop_piece(self, col: int, player: int) -> int:
        """
        Drops a piece (1 or 2) into the column.
        Returns the row index where the piece lands.
        """
        if not self.is_valid_column(col):
            raise ValueError(f"Column {col} is full or invalid.")

        for row in reversed(range(self.ROWS)):
            if self.grid[row][col] == 0:
                self.grid[row][col] = player
                return row

        # Should never trigger because we check validity first
        raise RuntimeError("Column unexpectedly full.")

    def serialise(self) -> str:
        """Return the board as a single string with 'o', 'a', 'b' for empty, player1, player2."""
        mapping = {0: 'o', 1: 'a', 2: 'b'}
        # Flatten the board row by row into a single string, separated by spaces
        return " ".join(mapping[cell] for row in self.grid for cell in row)