"""API FastAPI du jeu Motus + service du frontend statique."""
from __future__ import annotations

import uuid
from collections import OrderedDict
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from .game import MAX_ATTEMPTS, Game, GameStatus, InvalidGuess, LetterStatus
from .words import WORD_LENGTH, daily_word, random_word

STATIC_DIR = Path(__file__).resolve().parent.parent / "static"
MAX_STORED_GAMES = 5000  # garde-fou : on oublie les plus anciennes parties

app = FastAPI(title="Motus", version="1.0.0", description="API d'un jeu de mots à la Motus.")

# Stockage en mémoire : simple et suffisant pour un projet de démonstration.
# Pour de la production, on le remplacerait par Redis ou une base de données.
games: OrderedDict[str, Game] = OrderedDict()


# --------------------------------------------------------------------------- #
# Schémas
# --------------------------------------------------------------------------- #
class NewGameRequest(BaseModel):
    mode: Literal["random", "daily"] = "random"


class GuessRequest(BaseModel):
    word: str = Field(min_length=1, max_length=20)


class GuessOut(BaseModel):
    word: str
    result: list[LetterStatus]


class GameOut(BaseModel):
    id: str
    mode: Literal["random", "daily"]
    day: str | None
    word_length: int
    max_attempts: int
    first_letter: str
    guesses: list[GuessOut]
    status: GameStatus
    answer: str | None  # révélé uniquement quand la partie est terminée


# --------------------------------------------------------------------------- #
# Helpers
# --------------------------------------------------------------------------- #
def to_out(game_id: str, game: Game) -> GameOut:
    status = game.status
    return GameOut(
        id=game_id,
        mode=game.mode,  # type: ignore[arg-type]
        day=game.day,
        word_length=WORD_LENGTH,
        max_attempts=MAX_ATTEMPTS,
        first_letter=game.first_letter,
        guesses=[GuessOut(word=w, result=r) for w, r in zip(game.guesses, game.results)],
        status=status,
        answer=game.secret if status is not GameStatus.PLAYING else None,
    )


def get_game_or_404(game_id: str) -> Game:
    game = games.get(game_id)
    if game is None:
        raise HTTPException(status_code=404, detail="Partie introuvable.")
    return game


def store(game: Game) -> str:
    game_id = uuid.uuid4().hex
    games[game_id] = game
    while len(games) > MAX_STORED_GAMES:
        games.popitem(last=False)
    return game_id


# --------------------------------------------------------------------------- #
# Routes
# --------------------------------------------------------------------------- #
@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/api/games", response_model=GameOut, status_code=201)
def create_game(payload: NewGameRequest | None = None) -> GameOut:
    mode = payload.mode if payload else "random"
    if mode == "daily":
        today = datetime.now(timezone.utc).date()
        game = Game(secret=daily_word(today), mode="daily", day=today.isoformat())
    else:
        game = Game(secret=random_word())
    return to_out(store(game), game)


@app.get("/api/games/{game_id}", response_model=GameOut)
def read_game(game_id: str) -> GameOut:
    return to_out(game_id, get_game_or_404(game_id))


@app.post("/api/games/{game_id}/guesses", response_model=GameOut)
def submit_guess(game_id: str, payload: GuessRequest) -> GameOut:
    game = get_game_or_404(game_id)
    try:
        game.submit(payload.word)
    except InvalidGuess as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return to_out(game_id, game)


# Le frontend est servi à la racine (doit être monté en dernier).
app.mount("/", StaticFiles(directory=STATIC_DIR, html=True), name="static")
