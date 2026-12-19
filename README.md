# Motus

![CI](https://github.com/nico-dev-code/motus/actions/workflows/ci.yml/badge.svg)

Un jeu de mots inspiré du Motus télévisé : devine le mot de 5 lettres en 6 essais. La première lettre est donnée, et chaque proposition est évaluée lettre par lettre.

- 🟥 **case rouge** : bonne lettre, bien placée
- 🟡 **rond jaune** : bonne lettre, mal placée
- 🟦 **bleu foncé** : lettre absente

Deux modes : le **mot du jour** (identique pour tous les joueurs, une partie par jour) et la **partie libre**. Les statistiques (parties, victoires, séries, répartition) sont enregistrées dans le navigateur.

<!-- Ajoute ici une capture d'écran : ![Motus](docs/screenshot.png) -->

## Stack

| Couche | Choix |
| --- | --- |
| Backend | Python 3.12+, FastAPI, Pydantic |
| Frontend | HTML / CSS / JavaScript (modules ES), sans framework |
| Tests | pytest, TestClient de FastAPI |
| Déploiement | Docker, GitHub Actions (CI), Render |

## Lancer le projet

```bash
python -m venv .venv
source .venv/bin/activate          # Windows : .venv\Scripts\activate
pip install -r requirements-dev.txt

uvicorn app.main:app --reload
```

Puis ouvre <http://localhost:8000>. La documentation interactive de l'API est sur <http://localhost:8000/docs>.

### Avec Docker

```bash
docker build -t motus .
docker run -p 8000:8000 motus
```

### Tests

```bash
pytest
```

La CI GitHub Actions (`.github/workflows/ci.yml`) lance les tests sur Python 3.11, 3.12 et 3.13, puis construit l'image Docker et vérifie que le conteneur répond.

### Jouer depuis son téléphone

- **Sur le même Wi-Fi** : lance `uvicorn app.main:app --host 0.0.0.0`, trouve l'adresse IP locale de ton ordinateur (`ipconfig` sous Windows, `ifconfig`/`ip a` sous macOS/Linux) puis ouvre `http://<ton-ip>:8000` sur le téléphone. Si ça ne répond pas, vérifie que le pare-feu autorise le port 8000.
- **Depuis n'importe où (recommandé pour un portfolio)** : déploie l'app. Le fichier `render.yaml` permet un déploiement gratuit sur [Render](https://render.com) : *New > Blueprint*, choisis ton dépôt GitHub, et tu obtiens une URL publique à mettre dans ton CV. Le Dockerfile lit la variable `PORT`, il fonctionne donc aussi sur Railway ou Fly.io. L'offre gratuite de Render met l'app en veille après quelques minutes d'inactivité : le premier chargement peut prendre une trentaine de secondes.
- Sur iPhone (Safari) ou Android (Chrome), le menu « Ajouter à l'écran d'accueil » lance le jeu en plein écran comme une app.

## Architecture

```
app/
  words.py   chargement des dictionnaires + mot du jour déterministe
  data/      valid.txt (mots acceptés) et solutions.txt (mots à deviner)
  game.py    logique pure du jeu (aucune dépendance web)
  main.py    API FastAPI + service des fichiers statiques
static/      frontend (index.html, style.css, app.js)
scripts/     build_dictionary.py : régénère les dictionnaires
tests/       tests unitaires (logique) et d'intégration (API)
```

Choix de conception :

- **Logique séparée de l'API** : `game.py` ne connaît pas FastAPI, ce qui la rend triviale à tester.
- **Le secret ne quitte jamais le serveur** tant que la partie est en cours. Le client ne peut donc pas tricher en lisant les réponses réseau.
- **Lettres en double gérées correctement** : on attribue d'abord les lettres bien placées, puis les lettres mal placées avec ce qui reste du mot (voir `evaluate_guess`).
- **Mot du jour déterministe** : ordre mélangé avec une graine fixe, indexé par le nombre de jours depuis une date de référence (calculé en UTC, donc le mot change à minuit UTC).
- **Accents tolérés** : « élève » est normalisé en `ELEVE` avant validation.

## Dictionnaire

- `valid.txt` : ≈ 5 900 mots français de 5 lettres acceptés en proposition (accents ignorés).
- `solutions.txt` : ≈ 750 mots courants tirés comme mot secret. Ils sont filtrés par fréquence d'usage, sans pluriels, sans formes conjuguées évidentes et sans mots vulgaires.

Les listes viennent de [an-array-of-french-words](https://github.com/words/an-array-of-french-words) (licence MIT) et de [wordfreq](https://github.com/rspeer/wordfreq) pour la fréquence. Pour les régénérer, suis les instructions en tête de `scripts/build_dictionary.py`.

## API

| Méthode | Route | Rôle |
| --- | --- | --- |
| `POST` | `/api/games` | Crée une partie (`{"mode": "daily" \| "random"}`) |
| `GET` | `/api/games/{id}` | Reprend une partie |
| `POST` | `/api/games/{id}/guesses` | Soumet un mot (`{"word": "PLAGE"}`) |
| `GET` | `/api/health` | Vérification de l'état du service |

Les propositions invalides renvoient une erreur `422` avec un message lisible (mauvaise longueur, mot inconnu, mauvaise première lettre, partie terminée).

## Limites connues et pistes d'amélioration

- Les parties sont stockées **en mémoire** : un redémarrage les efface. Piste : Redis ou SQLite/PostgreSQL.
- La liste de solutions est filtrée automatiquement : quelques mots rares ou étranges peuvent encore passer. Piste : relire `solutions.txt` et compléter la liste de blocage du script.
- Pas de comptes utilisateurs : les statistiques sont locales au navigateur. Piste : authentification + classement.
- Pistes bonus : vraie PWA installable (manifest + service worker), thème clair/sombre, mode 6 ou 7 lettres, chronomètre.
