# Connect Four - Game Rules & Logic Requirements

## 1. Game Overview
Connect Four is a two-player strategy game where players take turns dropping colored discs into a vertically suspended grid. The objective is to be the first to form a horizontal, vertical, or diagonal line of four of one's own discs.

## 2. Board Specifications
* **Dimensions**: The board is a grid of **6 rows** and **7 columns**.
* **Data Structure**: A 2D list (Array of Arrays) representing the grid.
    * `ROWS = 6`
    * `COLS = 7`
* **Indexing**:
    * Row index `0` is the **top** of the board.
    * Row index `5` is the **bottom** of the board.
    * Columns are indexed `0` to `6` (left to right).
* **Cell Values**:
    * `0`: Empty slot.
    * `1`: Player 1's token.
    * `2`: Player 2's token.

## 3. Core Mechanics

### 3.1 Turn Structure
* The game is turn-based.
* **Player 1** always moves first.
* Turns alternate strictly between Player 1 and Player 2.
    * *Logic*: `current_player = 3 - current_player` (Switch 1↔2).

### 3.2 Move Validation
A move consists of selecting a column index (`col`). A move is **valid** only if:
1.  The column index is within bounds (`0 <= col < 7`).
2.  The specific column is not full (i.e., the top cell `grid[0][col]` is `0`).


### 3.3 Gravity Logic
When a token is dropped into a column:
* It must occupy the **lowest available row** (highest row index) in that column.
* The system iterates from the bottom row (`5`) up to the top (`0`) to find the first empty cell (`0`).

### 3.4 Win Conditions
A player wins if they place a token that creates a line of **4 consecutive tokens** of their color. The system checks four directions from the placed piece:
1.  **Horizontal**: (Row constant, Column +/-).
2.  **Vertical**: (Row +/-, Column constant).
3.  **Diagonal (Down-Right)**: (Row +, Column +).
4.  **Diagonal (Down-Left)**: (Row +, Column -).

### 3.5 Draw Condition
The game ends in a draw if:
* No player has won.
* The board is completely full (Total moves = `ROWS * COLS` = 42).

## 4. Game State Lifecycle

### 4.1 Initialization
* Board: All zeros.
* Current Player: `1`.
* Winner: `None`.
* Move Count: `0`.

### 4.2 State Update (Per Move)
1.  Validate column.
2.  Update board `grid[row][col]` with `current_player`.
3.  Increment `move_count`.
4.  Check for Win:
    * If **Win**: Set `winner` to `current_player`. Game ends.
5.  Check for Draw:
    * If **Draw**: Set `winner` to `0`. Game ends.
6.  If Game continues: Switch `current_player`.

## 5. Implementation Requirements (Backend)
* **Engine Class**: Logic should be encapsulated in a class (e.g., `ConnectFourEngine`).
* **Separation of Concerns**:
    * `Board` class handles grid operations and validation.
    * `Engine` class handles flow, turn switching, and win detection.
* **API Usage**:
    * Multiplayer games must enforce that the API requester matches the `current_turn_player` before processing the move.