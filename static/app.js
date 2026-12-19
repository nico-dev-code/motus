// Frontend de Motus : aucune dépendance, tout passe par l'API FastAPI.

const WORD_LENGTH = 5;
const MAX_ATTEMPTS = 6;
const FLIP_MS = WORD_LENGTH * 120 + 450;

const KEY_ROWS = [
  [..."AZERTYUIOP"],
  [..."QSDFGHJKLM"],
  ["ENTER", ..."WXCVBN", "BACK"],
];

const STORAGE = {
  mode: "motus-mode",
  dailyId: "motus-daily-id",
  stats: "motus-stats",
};

const $ = (selector) => document.querySelector(selector);
const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
const todayUtc = () => new Date().toISOString().slice(0, 10);

const state = {
  mode: readStorage(STORAGE.mode) === "random" ? "random" : "daily",
  game: null, // dernière vue de la partie renvoyée par le serveur
  typed: "", // lettres tapées après la première lettre imposée
  busy: false,
  revealRow: -1, // ligne à animer
};

// --------------------------------------------------------------------------- //
// Stockage local (try/catch : peut être indisponible en navigation privée)
// --------------------------------------------------------------------------- //
function readStorage(key) {
  try {
    return localStorage.getItem(key);
  } catch {
    return null;
  }
}

function writeStorage(key, value) {
  try {
    localStorage.setItem(key, value);
  } catch {
    /* on ignore : le jeu reste jouable sans persistance */
  }
}

// --------------------------------------------------------------------------- //
// API
// --------------------------------------------------------------------------- //
async function api(path, options = {}) {
  const response = await fetch(path, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    const message = typeof data.detail === "string" ? data.detail : "Proposition invalide.";
    const error = new Error(message);
    error.status = response.status;
    throw error;
  }
  return data;
}

async function loadGame(mode) {
  if (mode === "daily") {
    const savedId = readStorage(STORAGE.dailyId);
    if (savedId) {
      try {
        const game = await api(`/api/games/${savedId}`);
        if (game.day === todayUtc()) return game;
      } catch (error) {
        if (error.status !== 404) throw error;
      }
    }
    const game = await api("/api/games", { method: "POST", body: JSON.stringify({ mode }) });
    writeStorage(STORAGE.dailyId, game.id);
    return game;
  }
  return api("/api/games", { method: "POST", body: JSON.stringify({ mode }) });
}

async function startGame(mode) {
  if (state.busy) return;
  state.busy = true;
  state.mode = mode;
  writeStorage(STORAGE.mode, mode);
  state.typed = "";
  state.revealRow = -1;
  try {
    state.game = await loadGame(mode);
    render();
    if (state.game.status !== "playing") showEnd(state.game);
  } catch {
    flash("Impossible de joindre le serveur.");
  } finally {
    state.busy = false;
  }
}

// --------------------------------------------------------------------------- //
// Rendu
// --------------------------------------------------------------------------- //
function renderGrid() {
  const { game } = state;
  const grid = $("#grid");
  grid.replaceChildren();

  for (let r = 0; r < MAX_ATTEMPTS; r++) {
    const row = document.createElement("div");
    row.className = "row";
    row.setAttribute("role", "row");

    const submitted = game.guesses[r];
    const isCurrent = !submitted && r === game.guesses.length && game.status === "playing";
    if (isCurrent) row.classList.add("current");
    if (submitted && r === state.revealRow) row.classList.add("reveal");

    for (let c = 0; c < WORD_LENGTH; c++) {
      const cell = document.createElement("div");
      cell.className = "cell";
      cell.style.setProperty("--i", c);

      if (submitted) {
        cell.textContent = submitted.word[c];
        cell.classList.add(submitted.result[c]);
      } else if (c === 0) {
        cell.textContent = game.first_letter;
        cell.classList.add("hint");
      } else if (isCurrent) {
        const letter = state.typed[c - 1];
        cell.textContent = letter ?? "";
        if (letter) cell.classList.add("filled");
        else cell.textContent = "·";
      } else {
        cell.textContent = "·";
        cell.classList.add("hint");
      }
      row.append(cell);
    }
    grid.append(row);
  }
}

function keyStatuses() {
  const rank = { absent: 1, present: 2, correct: 3 };
  const best = {};
  for (const guess of state.game?.guesses ?? []) {
    [...guess.word].forEach((letter, i) => {
      const status = guess.result[i];
      if (!best[letter] || rank[status] > rank[best[letter]]) best[letter] = status;
    });
  }
  return best;
}

function renderKeyboard() {
  const statuses = keyStatuses();
  const keyboard = $("#keyboard");
  keyboard.replaceChildren();

  for (const letters of KEY_ROWS) {
    const row = document.createElement("div");
    row.className = "kb-row";
    for (const key of letters) {
      const button = document.createElement("button");
      button.type = "button";
      button.className = "key";
      button.dataset.key = key;
      if (key === "ENTER" || key === "BACK") {
        button.classList.add("wide");
        button.textContent = key === "ENTER" ? "Entrée" : "⌫";
        button.setAttribute("aria-label", key === "ENTER" ? "Valider" : "Effacer");
      } else {
        button.textContent = key;
        if (statuses[key]) button.classList.add(statuses[key]);
      }
      row.append(button);
    }
    keyboard.append(row);
  }
}

function renderModes() {
  document.querySelectorAll(".mode").forEach((button) => {
    button.setAttribute("aria-pressed", String(button.dataset.mode === state.mode));
  });
}

function render() {
  renderModes();
  renderGrid();
  renderKeyboard();
  const over = state.game && state.game.status !== "playing";
  if (!over) {
    $("#next-btn").hidden = true;
    flash("");
  }
}

// --------------------------------------------------------------------------- //
// Messages et fin de partie
// --------------------------------------------------------------------------- //
function flash(text) {
  $("#message").textContent = text;
}

function shakeCurrentRow() {
  const row = document.querySelector(".row.current");
  if (!row) return;
  row.classList.remove("shake");
  void row.offsetWidth; // relance l'animation
  row.classList.add("shake");
}

function showEnd(game) {
  const attempts = game.guesses.length;
  if (game.status === "won") {
    flash(attempts === 1 ? "Incroyable, du premier coup !" : `Bravo ! Trouvé en ${attempts} essais.`);
  } else {
    flash(`Perdu… le mot était ${game.answer}.`);
  }
  const next = $("#next-btn");
  next.hidden = false;
  next.textContent = state.mode === "daily" ? "Jouer une partie libre" : "Nouvelle partie";
}

// --------------------------------------------------------------------------- //
// Statistiques
// --------------------------------------------------------------------------- //
function defaultStats() {
  return { played: 0, won: 0, streak: 0, best: 0, dist: Array(MAX_ATTEMPTS).fill(0) };
}

function loadStats() {
  try {
    const parsed = JSON.parse(readStorage(STORAGE.stats));
    return { ...defaultStats(), ...(parsed ?? {}) };
  } catch {
    return defaultStats();
  }
}

function recordResult(game) {
  const stats = loadStats();
  stats.played += 1;
  if (game.status === "won") {
    stats.won += 1;
    stats.streak += 1;
    stats.best = Math.max(stats.best, stats.streak);
    stats.dist[game.guesses.length - 1] += 1;
  } else {
    stats.streak = 0;
  }
  writeStorage(STORAGE.stats, JSON.stringify(stats));
}

function openStats() {
  const stats = loadStats();
  const winRate = stats.played ? Math.round((stats.won / stats.played) * 100) : 0;
  const maxCount = Math.max(1, ...stats.dist);
  const bestIndex = stats.dist.indexOf(Math.max(...stats.dist));

  const tiles = [
    [stats.played, "Parties"],
    [`${winRate}%`, "Victoires"],
    [stats.streak, "Série"],
    [stats.best, "Meilleure série"],
  ]
    .map(([value, label]) => `<div><strong>${value}</strong><span>${label}</span></div>`)
    .join("");

  const bars = stats.dist
    .map((count, i) => {
      const width = Math.max(8, Math.round((count / maxCount) * 100));
      const best = count > 0 && i === bestIndex ? " best" : "";
      return `<div class="dist-row"><span>${i + 1}</span><div class="dist-bar${best}" style="width:${width}%">${count}</div></div>`;
    })
    .join("");

  $("#stats-body").innerHTML = `<div class="stat-tiles">${tiles}</div><div class="dist">${bars}</div>`;
  $("#stats-dialog").showModal();
}

// --------------------------------------------------------------------------- //
// Saisie
// --------------------------------------------------------------------------- //
async function submitGuess() {
  const { game } = state;
  if (!game || game.status !== "playing" || state.busy) return;

  if (state.typed.length !== WORD_LENGTH - 1) {
    flash("Mot trop court.");
    shakeCurrentRow();
    return;
  }

  state.busy = true;
  try {
    const updated = await api(`/api/games/${game.id}/guesses`, {
      method: "POST",
      body: JSON.stringify({ word: game.first_letter + state.typed }),
    });
    state.revealRow = updated.guesses.length - 1;
    state.game = updated;
    state.typed = "";
    flash("");
    renderGrid();

    await sleep(FLIP_MS); // on attend la fin de l'animation avant de dévoiler le clavier
    renderKeyboard();
    if (updated.status !== "playing") {
      recordResult(updated);
      showEnd(updated);
    }
  } catch (error) {
    flash(error.message);
    shakeCurrentRow();
  } finally {
    state.busy = false;
  }
}

function handleKey(key) {
  const { game } = state;
  if (!game || game.status !== "playing" || state.busy) return;

  if (key === "ENTER") {
    submitGuess();
  } else if (key === "BACK") {
    state.typed = state.typed.slice(0, -1);
    flash("");
    renderGrid();
  } else if (/^[A-Z]$/.test(key) && state.typed.length < WORD_LENGTH - 1) {
    state.typed += key;
    flash("");
    renderGrid();
  }
}

// --------------------------------------------------------------------------- //
// Écouteurs
// --------------------------------------------------------------------------- //
document.addEventListener("keydown", (event) => {
  if ($("#stats-dialog").open || event.ctrlKey || event.metaKey || event.altKey) return;
  if (event.key === "Enter") {
    event.preventDefault(); // évite de « cliquer » sur le bouton qui a le focus
    handleKey("ENTER");
  } else if (event.key === "Backspace") {
    handleKey("BACK");
  } else if (/^[a-zA-Z]$/.test(event.key)) {
    handleKey(event.key.toUpperCase());
  }
});

$("#keyboard").addEventListener("click", (event) => {
  const button = event.target.closest(".key");
  if (button) handleKey(button.dataset.key);
});

document.querySelectorAll(".mode").forEach((button) => {
  button.addEventListener("click", () => {
    if (button.dataset.mode !== state.mode) startGame(button.dataset.mode);
  });
});

$("#next-btn").addEventListener("click", () => startGame("random"));
$("#stats-btn").addEventListener("click", openStats);

startGame(state.mode);
