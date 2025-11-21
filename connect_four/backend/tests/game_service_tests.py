import pytest
from connect_four.backend.app.services.game_service import GameService
from connect_four.backend.app.game.engine import ConnectFourEngine


# ------------------------------
# Fixtures
# ------------------------------
@pytest.fixture
def service():
    return GameService()


# ------------------------------
# Tests
# ------------------------------
def test_create_game_stores_engine(service):
    game_id = service.create_game()

    # The game_id should exist in the service
    assert game_id in service.games

    engine = service.games[game_id]
    assert isinstance(engine, ConnectFourEngine)


def test_get_game_returns_engine(service):
    game_id = service.create_game()
    engine = service.get_game(game_id)

    assert isinstance(engine, ConnectFourEngine)
    assert engine is service.games[game_id]  # same instance


def test_get_game_not_found(service):
    with pytest.raises(KeyError):
        service.get_game("does-not-exist")


def test_reset_game_replaces_engine(service):
    game_id = service.create_game()
    old_engine = service.games[game_id]

    service.reset_game(game_id)
    new_engine = service.games[game_id]

    assert isinstance(new_engine, ConnectFourEngine)
    assert new_engine is not old_engine  # should be a new instance


def test_reset_game_not_found(service):
    with pytest.raises(KeyError):
        service.reset_game("missing-id")


def test_creating_multiple_games_are_independent(service):
    id1 = service.create_game()
    id2 = service.create_game()

    assert id1 != id2
    assert id1 in service.games
    assert id2 in service.games

    # Engines must be separate
    assert service.games[id1] is not service.games[id2]
