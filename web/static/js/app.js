const canvas = document.getElementById("canvas");
const wordBank = document.getElementById("wordBank");
const tokenTemplate = document.getElementById("tokenTemplate");

let idCounter = 1;
let clickSpawnCount = 0;
const knownWords = new Set();

wordBank.querySelectorAll(".word-chip").forEach((chip) => {
  knownWords.add((chip.dataset.word || chip.textContent || "").trim());
  attachChipDragStart(chip);
});

function attachChipDragStart(chip) {
  chip.addEventListener("dragstart", (event) => {
    const word = (chip.dataset.word || chip.textContent || "").trim();
    const emoji = (chip.dataset.emoji || "").trim();
    event.dataTransfer.setData("text/plain", word);
    event.dataTransfer.setData("application/json", JSON.stringify({ word, emoji }));
    event.dataTransfer.effectAllowed = "copy";
  });

  chip.addEventListener("click", () => {
    const word = (chip.dataset.word || chip.textContent || "").trim();
    const emoji = (chip.dataset.emoji || "").trim();
    if (!word) {
      return;
    }

    const point = getNextSpawnPoint();
    createToken(word, emoji, point.x, point.y);
  });
}

function getNextSpawnPoint() {
  const rect = canvas.getBoundingClientRect();
  const columns = 4;
  const spacing = 34;
  const offsetX = (clickSpawnCount % columns) * spacing;
  const offsetY = Math.floor(clickSpawnCount / columns) % columns * spacing;
  clickSpawnCount += 1;

  return {
    x: rect.width / 2 + offsetX - spacing * 1.5,
    y: rect.height / 2 + offsetY - spacing * 1.5,
  };
}

function addWordToBank(word, emoji = "") {
  const cleanedWord = (word || "").trim();
  const cleanedEmoji = (emoji || "").trim();
  if (!cleanedWord || knownWords.has(cleanedWord)) {
    return;
  }

  const chip = document.createElement("button");
  chip.className = "word-chip";
  chip.type = "button";
  chip.draggable = true;
  chip.dataset.word = cleanedWord;
  chip.dataset.emoji = cleanedEmoji;
  chip.textContent = cleanedEmoji ? `${cleanedEmoji} ${cleanedWord}` : cleanedWord;

  attachChipDragStart(chip);
  wordBank.appendChild(chip);
  knownWords.add(cleanedWord);
}

canvas.addEventListener("dragover", (event) => {
  event.preventDefault();
  canvas.classList.add("drag-over");
});

canvas.addEventListener("dragleave", () => {
  canvas.classList.remove("drag-over");
});

canvas.addEventListener("drop", (event) => {
  event.preventDefault();
  canvas.classList.remove("drag-over");

  const payloadText = event.dataTransfer.getData("application/json");
  let word = "";
  let emoji = "";

  if (payloadText) {
    try {
      const parsed = JSON.parse(payloadText);
      word = String(parsed.word || "").trim();
      emoji = String(parsed.emoji || "").trim();
    } catch (_error) {
      word = event.dataTransfer.getData("text/plain").trim();
    }
  } else {
    word = event.dataTransfer.getData("text/plain").trim();
  }

  if (!word) {
    return;
  }

  const point = getCanvasPoint(event.clientX, event.clientY);
  createToken(word, emoji, point.x, point.y);
});

function getCanvasPoint(clientX, clientY) {
  const rect = canvas.getBoundingClientRect();
  return {
    x: clientX - rect.left,
    y: clientY - rect.top,
  };
}

function createToken(word, emoji, x, y) {
  const node = tokenTemplate.content.firstElementChild.cloneNode(true);
  const cleanedEmoji = (emoji || "").trim();
  node.querySelector(".label").textContent = cleanedEmoji ? `${cleanedEmoji} ${word}` : word;
  node.dataset.word = word;
  node.dataset.emoji = cleanedEmoji;
  node.dataset.id = String(idCounter++);

  canvas.appendChild(node);

  const { left, top } = clampTokenPosition(node, x, y);
  node.style.left = `${left}px`;
  node.style.top = `${top}px`;

  makeTokenDraggable(node);
  hideHint();
  return node;
}

function hideHint() {
  const hint = canvas.querySelector(".canvas-hint");
  if (hint) {
    hint.style.display = "none";
  }
}

function makeTokenDraggable(token) {
  token.addEventListener("pointerdown", (downEvent) => {
    if (token.classList.contains("combining")) {
      return;
    }

    downEvent.preventDefault();
    token.classList.add("dragging");

    const startRect = token.getBoundingClientRect();
    const offsetX = downEvent.clientX - startRect.left;
    const offsetY = downEvent.clientY - startRect.top;

    token.setPointerCapture(downEvent.pointerId);

    const onMove = (moveEvent) => {
      const point = getCanvasPoint(moveEvent.clientX - offsetX, moveEvent.clientY - offsetY);
      const { left, top } = clampTokenPosition(token, point.x, point.y, false);
      token.style.left = `${left}px`;
      token.style.top = `${top}px`;
    };

    const onUp = async (upEvent) => {
      token.releasePointerCapture(upEvent.pointerId);
      token.classList.remove("dragging");
      token.removeEventListener("pointermove", onMove);
      token.removeEventListener("pointerup", onUp);
      token.removeEventListener("pointercancel", onUp);

      const overlap = findBestOverlap(token);
      if (overlap) {
        await combineTokens(token, overlap);
      }
    };

    token.addEventListener("pointermove", onMove);
    token.addEventListener("pointerup", onUp);
    token.addEventListener("pointercancel", onUp);
  });
}

function clampTokenPosition(token, left, top, center = true) {
  const canvasRect = canvas.getBoundingClientRect();
  const tokenRect = token.getBoundingClientRect();

  let x = left;
  let y = top;

  if (center) {
    x -= tokenRect.width / 2;
    y -= tokenRect.height / 2;
  }

  const minX = 0;
  const minY = 0;
  const maxX = canvasRect.width - tokenRect.width;
  const maxY = canvasRect.height - tokenRect.height;

  return {
    left: Math.max(minX, Math.min(maxX, x)),
    top: Math.max(minY, Math.min(maxY, y)),
  };
}

function findBestOverlap(activeToken) {
  const activeRect = activeToken.getBoundingClientRect();
  const others = Array.from(canvas.querySelectorAll(".word-token")).filter(
    (token) => token !== activeToken && !token.classList.contains("combining")
  );

  let best = null;
  let bestArea = 0;

  others.forEach((token) => {
    const rect = token.getBoundingClientRect();
    const xOverlap = Math.max(0, Math.min(activeRect.right, rect.right) - Math.max(activeRect.left, rect.left));
    const yOverlap = Math.max(0, Math.min(activeRect.bottom, rect.bottom) - Math.max(activeRect.top, rect.top));
    const area = xOverlap * yOverlap;

    if (area > bestArea) {
      bestArea = area;
      best = token;
    }
  });

  return bestArea > 150 ? best : null;
}

function setCombiningState(tokens, isCombining) {
  tokens.forEach((token) => {
    token.classList.toggle("combining", isCombining);
    token.setAttribute("aria-busy", isCombining ? "true" : "false");
  });
}

async function combineTokens(first, second) {
  if (first.classList.contains("combining") || second.classList.contains("combining")) {
    return;
  }

  const firstWord = first.dataset.word;
  const secondWord = second.dataset.word;
  setCombiningState([first, second], true);

  try {
    const response = await fetch("/api/combine", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ first: firstWord, second: secondWord }),
    });

    if (!response.ok) {
      throw new Error("Combination request failed");
    }

    const payload = await response.json();
    const result = payload.result || {};
    const resultWord = (result.name || `${firstWord}-${secondWord}`).trim();
    const resultEmoji = (result.emoji || "").trim();
    addWordToBank(resultWord, resultEmoji);

    const firstRect = first.getBoundingClientRect();
    const secondRect = second.getBoundingClientRect();
    const canvasRect = canvas.getBoundingClientRect();

    const midX = (firstRect.left + secondRect.left) / 2 - canvasRect.left;
    const midY = (firstRect.top + secondRect.top) / 2 - canvasRect.top;

    first.remove();
    second.remove();

    const newToken = createToken(resultWord, resultEmoji, midX, midY);
    newToken.classList.add("combined");
    setTimeout(() => newToken.classList.remove("combined"), 500);
  } catch (error) {
    setCombiningState([first, second], false);
    console.error(error);
  }
}
