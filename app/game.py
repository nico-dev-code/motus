"""Logique pure du jeu, sans aucune dépendance au web (facile à tester)."""
from __future__ import annotations

import unicodedata
from collections import Counter
from dataclasses import dataclass, field
from enum import Enum

from .words import VALID_WORDS, WORD_LENGTH

MAX_ATTEMPTS = 6


class LetterStatus(str, Enum):
    CORRECT = "correct"  # bonne lettre, bonne place
    PRESENT = "present"  # bonne lettre, mauvaise place
    ABSENT = "absent"  # lettre absente (ou déjà épuisée)


class GameStatus(str, Enum):
    PLAYING = "playing"
    WON = "won"
    LOST = "lost"


class InvalidGuess(ValueError):
    """Proposition refusée (message destiné au joueur)."""


def normalize(word: str) -> str:
    """Met en majuscules et retire les accents : « élève » -> « ELEVE »."""
    decomposed = unicodedata.normalize("NFD", word.strip())
    return "".join(c for c in decomposed if unicodedata.category(c) != "Mn").upper()


def evaluate_guess(secret: str, guess: str) -> list[LetterStatus]:
    """Compare une proposition au mot secret.

    Gère correctement les lettres en double : une lettre du secret ne peut
    « valider » qu'une seule lettre de la proposition. On traite donc d'abord
    les lettres bien placées, puis les lettres mal placées avec ce qui reste.
    """
    if len(secret) != len(guess):
        raise ValueError("Le secret et la proposition doivent avoir la même longueur.")

    result = [LetterStatus.ABSENT] * len(secret)
    remaining: Counter[str] = Counter()

    for i, (s, g) in enumerate(zip(secret, guess)):
        if s == g:
            result[i] = LetterStatus.CORRECT
        else:
            remaining[s] += 1

    for i, g in enumerate(guess):
        if result[i] is LetterStatus.CORRECT:
            continue
        if remaining[g] > 0:
            result[i] = LetterStatus.PRESENT
            remaining[g] -= 1

    return result


@dataclass
class Game:
    secret: str
    mode: str = "random"
    day: str | None = None  # date ISO du mot du jour (mode "daily")
    guesses: list[str] = field(default_factory=list)
    results: list[list[LetterStatus]] = field(default_factory=list)

    @property
    def first_letter(self) -> str:
        return self.secret[0]

    @property
    def status(self) -> GameStatus:
        if self.guesses and self.guesses[-1] == self.secret:
            return GameStatus.WON
        if len(self.guesses) >= MAX_ATTEMPTS:
            return GameStatus.LOST
        return GameStatus.PLAYING

    def submit(self, raw_word: str) -> list[LetterStatus]:
        """Valide puis enregistre une proposition. Lève InvalidGuess si refusée."""
        if self.status is not GameStatus.PLAYING:
            raise InvalidGuess("La partie est terminée.")

        word = normalize(raw_word)
        if len(word) != WORD_LENGTH:
            raise InvalidGuess(f"Le mot doit faire {WORD_LENGTH} lettres.")
        if not (word.isascii() and word.isalpha()):
            raise InvalidGuess("Seules les lettres sont autorisées.")
        if word[0] != self.first_letter:
            raise InvalidGuess(f"Le mot doit commencer par {self.first_letter}.")
        if word not in VALID_WORDS:
            raise InvalidGuess("Ce mot n'est pas dans le dictionnaire.")

        result = evaluate_guess(self.secret, word)
        self.guesses.append(word)
        self.results.append(result)
        return result
