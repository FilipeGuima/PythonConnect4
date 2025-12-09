from .board import Board

class ConnectFourEngine:
    def __init__(self):
        self.board = Board()
        self.current_player = 1
        self.winner = None
        self.move_count = 0

    def make_move(self, col: int):
        if self.winner:
            raise ValueError("Game already finished.")

        row = self.board.drop_piece(col, self.current_player)
        self.move_count += 1

        win, win_type = self._check_win(row, col, self.current_player)

        if win:
            # Store richer winner info
            self.winner = {
                "player": self.current_player,
                "win_type": win_type
            }

        elif self.move_count == self.board.ROWS * self.board.COLS:
            self.winner = {"player": 0, "win_type": None}  # draw

        else:
            self.current_player = 3 - self.current_player  # switch 1 ↔ 2

        return row

    def get_move_count(self):
        return self.move_count

    def get_legal_moves(self):
        """Return a list of column indices where a move can still be made."""
        return [c for c in range(len(self.board.grid[0])) if self.board.grid[0][c] == 0]

    def _check_win(self, row: int, col: int, player: int):
        if self._check_dir(row, col, player, 0, 1):  # horizontal
            return True, "HORIZONTAL"
        if self._check_dir(row, col, player, 1, 0):  # vertical
            return True, "VERTICAL"
        if self._check_dir(row, col, player, 1, 1):  # diag down-right
            return True, "DIAGONAL"
        if self._check_dir(row, col, player, 1, -1):  # diag down-left
            return True, "DIAGONAL"
        return False, None

    def _check_dir(self, row, col, player, d_row, d_col):
        """ Count same-color pieces in both directions. """
        count = 1
        count += self._count_one_dir(row, col, player, d_row, d_col)
        count += self._count_one_dir(row, col, player, -d_row, -d_col)
        return count >= 4

    def _count_one_dir(self, row, col, player, d_row, d_col):
        count = 0
        r, c = row + d_row, col + d_col

        while 0 <= r < self.board.ROWS and 0 <= c < self.board.COLS:
            if self.board.grid[r][c] == player:
                count += 1
                r += d_row
                c += d_col
            else:
                break

        return count
