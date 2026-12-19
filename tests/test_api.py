import pytest
from fastapi.testclient import TestClient

from app import main
from app.game import MAX_ATTEMPTS

client = TestClient(main.app)


@pytest.fixture(autouse=True)
def clean_store():
    main.games.clear()
    yield
    main.games.clear()


def new_game(secret=None, mode="random"):
    data = client.post("/api/games", json={"mode": mode}).json()
    if secret:
        main.games[data["id"]].secret = secret
        data["first_letter"] = secret[0]
    return data


def test_health():
    assert client.get("/api/health").json() == {"status": "ok"}


def test_create_game_hides_the_answer():
    response = client.post("/api/games", json={})
    assert response.status_code == 201
    body = response.json()
    assert body["status"] == "playing"
    assert body["answer"] is None
    assert body["guesses"] == []
    assert len(body["first_letter"]) == 1
    assert body["max_attempts"] == MAX_ATTEMPTS


def test_create_game_without_body_defaults_to_random():
    assert client.post("/api/games").json()["mode"] == "random"


def test_unknown_mode_is_rejected():
    assert client.post("/api/games", json={"mode": "nope"}).status_code == 422


def test_daily_games_share_the_same_secret():
    a, b = new_game(mode="daily"), new_game(mode="daily")
    assert a["day"] == b["day"]
    assert main.games[a["id"]].secret == main.games[b["id"]].secret


def test_read_unknown_game_is_404():
    assert client.get("/api/games/does-not-exist").status_code == 404


def test_guess_returns_per_letter_feedback():
    game = new_game(secret="PLAGE")
    body = client.post(f"/api/games/{game['id']}/guesses", json={"word": "PLUME"}).json()
    assert body["guesses"][0]["word"] == "PLUME"
    assert body["guesses"][0]["result"] == ["correct", "correct", "absent", "absent", "correct"]
    assert body["status"] == "playing"
    assert body["answer"] is None


def test_winning_reveals_the_answer():
    game = new_game(secret="PLAGE")
    body = client.post(f"/api/games/{game['id']}/guesses", json={"word": "plage"}).json()
    assert body["status"] == "won"
    assert body["answer"] == "PLAGE"


def test_losing_reveals_the_answer():
    game = new_game(secret="PLAGE")
    for _ in range(MAX_ATTEMPTS):
        body = client.post(f"/api/games/{game['id']}/guesses", json={"word": "PLUME"}).json()
    assert body["status"] == "lost"
    assert body["answer"] == "PLAGE"


def test_invalid_word_returns_422_with_message():
    game = new_game(secret="PLAGE")
    response = client.post(f"/api/games/{game['id']}/guesses", json={"word": "PXXXX"})
    assert response.status_code == 422
    assert "dictionnaire" in response.json()["detail"]


def test_guess_on_finished_game_is_refused():
    game = new_game(secret="PLAGE")
    client.post(f"/api/games/{game['id']}/guesses", json={"word": "PLAGE"})
    response = client.post(f"/api/games/{game['id']}/guesses", json={"word": "PLUME"})
    assert response.status_code == 422


def test_guess_on_unknown_game_is_404():
    assert client.post("/api/games/nope/guesses", json={"word": "PLAGE"}).status_code == 404


def test_game_can_be_resumed_with_get():
    game = new_game(secret="PLAGE")
    client.post(f"/api/games/{game['id']}/guesses", json={"word": "PLUME"})
    resumed = client.get(f"/api/games/{game['id']}").json()
    assert len(resumed["guesses"]) == 1


def test_store_is_capped(monkeypatch):
    monkeypatch.setattr(main, "MAX_STORED_GAMES", 3)
    for _ in range(5):
        client.post("/api/games")
    assert len(main.games) == 3


def test_frontend_is_served():
    response = client.get("/")
    assert response.status_code == 200
    assert "MOTUS" in response.text
