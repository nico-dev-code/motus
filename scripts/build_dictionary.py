"""Génère app/data/valid.txt et app/data/solutions.txt.

Sources (libres) :
  - an-array-of-french-words (MIT) : liste exhaustive des formes françaises,
    utilisée pour les propositions acceptées.
  - wordfreq : fréquence d'usage, pour ne choisir comme solutions que des mots courants.

Usage :
  npm pack an-array-of-french-words@2.0.0 && tar xzf an-array-of-french-words-*.tgz
  pip install wordfreq
  python scripts/build_dictionary.py package/index.json
"""
import json
import sys
import unicodedata
from pathlib import Path

from wordfreq import zipf_frequency

LENGTH = 5
MIN_ZIPF = 3.8  # seuil de fréquence pour être une solution

# Terminaisons typiques de formes conjuguées / pluriels : peu intéressants à deviner.
BAD_ENDINGS = ("S", "Z", "AIT", "AIENT", "ERAI", "IRAI", "URAI", "ASSE", "ISSE", "USSE", "ONT")
# Mots vulgaires ou offensants à ne jamais proposer comme solution (restent acceptés en saisie).
BLOCKLIST = {"NIQUE", "MERDE", "CONNE", "PUTES", "SALOP", "BITES", "COUIL", "CUL", "FOUTU", "BORDEL", "SALOPE", "PUTAI", "ENCUL", "NIQUA", "FOUTR"}
OUT = Path(__file__).resolve().parent.parent / "app" / "data"


def strip_accents(word: str) -> str:
    decomposed = unicodedata.normalize("NFD", word)
    return "".join(c for c in decomposed if unicodedata.category(c) != "Mn").upper()


def main(source: str) -> None:
    raw = json.loads(Path(source).read_text(encoding="utf-8"))
    valid: set[str] = set()
    best_freq: dict[str, float] = {}

    for original in raw:
        word = strip_accents(original)
        if len(word) != LENGTH or not (word.isascii() and word.isalpha()):
            continue
        valid.add(word)
        freq = zipf_frequency(original, "fr")
        best_freq[word] = max(best_freq.get(word, 0.0), freq)

    solutions = sorted(
        w
        for w, f in best_freq.items()
        if f >= MIN_ZIPF and not w.endswith(BAD_ENDINGS) and w not in BLOCKLIST
    )

    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "valid.txt").write_text("\n".join(sorted(valid)) + "\n", encoding="utf-8")
    (OUT / "solutions.txt").write_text("\n".join(solutions) + "\n", encoding="utf-8")
    print(f"{len(valid)} mots valides, {len(solutions)} solutions")


if __name__ == "__main__":
    main(sys.argv[1])
