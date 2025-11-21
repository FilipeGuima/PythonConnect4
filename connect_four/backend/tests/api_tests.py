from fastapi.testclient import TestClient

from connect_four.backend.app.main import app  # adjust if your main file is elsewhere

client = TestClient(app)


# ---------------------------------------------------------
# Helper
# ---------------------------------------------------------
def create_game():
    response = client.post("/games/create")
    assert response.status_code == 200
    game_id = response.json()["game_id"]
    assert isinstance(game_id, str)
    return game_id


# ---------------------------------------------------------
# Tests
# ---------------------------------------------------------

def test_create_game():
    response = client.post("/games/create")
    assert response.status_code == 200

    data = response.json()
    assert "game_id" in data
    assert isinstance(data["game_id"], str)


def test_get_game_state_initial():
    game_id = create_game()

    response = client.get(f"/games/{game_id}/state")
    assert response.status_code == 200

    state = response.json()
    assert "board" in state
    assert "current_player" in state
    assert "winner" in state

    # Check initial board
    for row in state["board"]:
        assert all(cell == 0 for cell in row)

    assert state["current_player"] == 1
    assert state["winner"] is None


def test_make_valid_move():
    game_id = create_game()
    response = client.post(f"/games/{game_id}/move", json={"column": 0})
    assert response.status_code == 200

    data = response.json()

    assert data["row"] == 5  # bottom-most row
    assert data["board"][5][0] == 1
    assert data["current_player"] == 2  # switched turn
    assert data["winner"] is None


def test_invalid_column_move():
    game_id = create_game()
    response = client.post(f"/games/{game_id}/move", json={"column": 99})
    assert response.status_code == 400  # column out of range


def test_get_game_nonexistent():
    response = client.get("/games/does-not-exist/state")
    assert response.status_code == 404


def test_reset_game():
    game_id = create_game()

    # Make a move first
    client.post(f"/games/{game_id}/move", json={"column": 0})

    # Reset
    response = client.post(f"/games/{game_id}/reset")
    assert response.status_code == 200
    assert response.json() == {"status": "reset"}

    # Board should be empty again
    state = client.get(f"/games/{game_id}/state").json()

    for row in state["board"]:
        assert all(cell == 0 for cell in row)

    assert state["current_player"] == 1
    assert state["winner"] is None


def test_make_move_game_not_found():
    response = client.post("/games/unknown-id/move", json={"column": 0})
    assert response.status_code == 404


def test_reset_game_not_found():
    response = client.post("/games/unknown-id/reset")
    assert response.status_code == 404


def test_full_column_error():
    """
    Fill one column completely, then try again -> should get 400.
    """
    game_id = create_game()

    # Drop 6 tokens into column 0
    for _ in range(6):
        client.post(f"/games/{game_id}/move", json={"column": 0})

    # 7th move in same column should fail
    response = client.post(f"/games/{game_id}/move", json={"column": 0})
    assert response.status_code == 400
