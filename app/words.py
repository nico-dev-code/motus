"""Dictionnaires du jeu : mots à deviner et mots acceptés comme propositions.

Les listes sont générées par scripts/build_dictionary.py et stockées dans app/data/ :
  - solutions.txt : mots courants, tirés comme mot secret ;
  - valid.txt     : toutes les formes françaises de 5 lettres, acceptées en saisie.

Tous les mots sont en majuscules, sans accents, et font WORD_LENGTH lettres.
"""
from __future__ import annotations

import random
from datetime import date
from pathlib import Path

WORD_LENGTH = 5
DATA_DIR = Path(__file__).resolve().parent / "data"


def _load(filename: str) -> tuple[str, ...]:
    text = (DATA_DIR / filename).read_text(encoding="utf-8")
    words = {w.strip() for w in text.splitlines()}
    return tuple(sorted(w for w in words if len(w) == WORD_LENGTH and w.isascii() and w.isalpha()))


SOLUTIONS: tuple[str, ...] = _load("solutions.txt")
VALID_WORDS: frozenset[str] = frozenset(_load("valid.txt")) | frozenset(SOLUTIONS)

_DAILY_EPOCH = date(2026, 1, 1)
# Ordre mélangé mais stable : le mot du jour est le même pour tout le monde.
_DAILY_ORDER: tuple[str, ...] = tuple(random.Random(2026).sample(SOLUTIONS, len(SOLUTIONS)))


def daily_word(day: date) -> str:
    """Retourne le mot du jour, déterministe pour une date donnée."""
    return _DAILY_ORDER[(day - _DAILY_EPOCH).days % len(_DAILY_ORDER)]


def random_word(rng: random.Random | None = None) -> str:
    """Retourne un mot aléatoire parmi les solutions."""
    return (rng or random).choice(SOLUTIONS)
