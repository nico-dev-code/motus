import random
from datetime import date

import pytest

from app.game import MAX_ATTEMPTS, Game, GameStatus, InvalidGuess, LetterStatus, evaluate_guess, normalize
from app.words import SOLUTIONS, VALID_WORDS, WORD_LENGTH, daily_word, random_word

C, P, A = LetterStatus.CORRECT, LetterStatus.PRESENT, LetterStatus.ABSENT


# --------------------------- dictionnaire ---------------------------------- #
def test_all_words_are_valid_format():
    for word in VALID_WORDS:
        assert len(word) == WORD_LENGTH, word
        assert word.isascii() and word.isalpha() and word.isupper(), word


def test_solutions_are_in_valid_words_and_unique():
    assert len(SOLUTIONS) == len(set(SOLUTIONS))
    assert set(SOLUTIONS) <= VALID_WORDS
    assert len(SOLUTIONS) >= 100


def test_daily_word_is_deterministic():
    day = date(2026, 12, 19)
    assert daily_word(day) == daily_word(day)
    assert daily_word(day) in SOLUTIONS


def test_daily_word_changes_from_one_day_to_the_next():
    assert daily_word(date(2026, 12, 19)) != daily_word(date(2026, 12, 20))


def test_random_word_is_a_solution():
    assert random_word(random.Random(1)) in SOLUTIONS


# --------------------------- normalisation --------------------------------- #
def test_normalize_strips_accents_and_uppercases():
    assert normalize("  élève ") == "ELEVE"
    assert normalize("noël") == "NOEL"


# --------------------------- évaluation ------------------------------------ #
def test_exact_match():
    assert evaluate_guess("PLAGE", "PLAGE") == [C] * 5


def test_no_common_letters():
    assert evaluate_guess("PLAGE", "TUBOS") == [A] * 5


def test_misplaced_letters():
    assert evaluate_guess("PLAGE", "EGALP") == [P, P, C, P, P]


def test_duplicate_in_guess_only_one_credit():
    # LIVRE ne contient qu'un L : le second L de LILAS ne doit pas être « présent ».
    assert evaluate_guess("LIVRE", "LILAS") == [C, C, A, A, A]


def test_duplicate_letters_present_and_correct():
    # ELEVE : E aux positions 0, 2, 4. Le E central de EERIE est mal placé.
    assert evaluate_guess("ELEVE", "EERIE") == [C, P, A, A, C]


def test_second_occurrence_is_absent_when_secret_has_only_one():
    # CARTE n'a qu'un R : le premier R de RACER est « présent », le second « absent ».
    assert evaluate_guess("CARTE", "RACER") == [P, C, P, P, A]


def test_evaluate_rejects_length_mismatch():
    with pytest.raises(ValueError):
        evaluate_guess("PLAGE", "PLAG")


# --------------------------- partie ---------------------------------------- #
def make_game(secret="PLAGE"):
    return Game(secret=secret)


def test_new_game_is_playing_with_first_letter():
    game = make_game()
    assert game.status is GameStatus.PLAYING
    assert game.first_letter == "P"


def test_win():
    game = make_game("PLAGE")
    game.submit("plage")
    assert game.status is GameStatus.WON


def test_win_with_accents_and_lowercase():
    game = make_game("ELEVE")
    game.submit("élève")
    assert game.status is GameStatus.WON


def test_lose_after_max_attempts():
    game = make_game("PLAGE")
    for _ in range(MAX_ATTEMPTS):
        game.submit("PLUME")
    assert game.status is GameStatus.LOST


@pytest.mark.parametrize(
    "word, message",
    [
        ("PLA", "5 lettres"),
        ("PLAGES", "5 lettres"),
        ("P4AGE", "lettres"),
        ("TABLE", "commencer par P"),
        ("PXXXX", "dictionnaire"),
    ],
)
def test_invalid_guesses_are_rejected_and_not_counted(word, message):
    game = make_game("PLAGE")
    with pytest.raises(InvalidGuess, match=message):
        game.submit(word)
    assert game.guesses == []


def test_cannot_play_after_the_game_is_over():
    game = make_game("PLAGE")
    game.submit("PLAGE")
    with pytest.raises(InvalidGuess, match="terminée"):
        game.submit("PLUME")


# --------------------------- dictionnaire français ------------------------- #
def test_dictionary_is_large_and_clean():
    assert len(VALID_WORDS) > 3000
    assert len(SOLUTIONS) > 500
    # Les solutions sont des mots courants : ni pluriels en -S ni mots vulgaires.
    assert not any(w.endswith("S") for w in SOLUTIONS)
    assert not {"NIQUE", "MERDE"} & set(SOLUTIONS)


def test_accented_words_are_accepted_once_normalized():
    # « élève » (ELEVE), « été » (ETE) etc. : la normalisation retire les accents.
    assert normalize("élève") in VALID_WORDS
