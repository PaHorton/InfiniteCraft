const canvas = document.getElementById("canvas");
const wordBank = document.getElementById("wordBank");
const tokenTemplate = document.getElementById("tokenTemplate");

let idCounter = 1;

wordBank.querySelectorAll(".word-chip").forEach((chip) => {
  chip.addEventListener("dragstart", (event) => {
    event.dataTransfer.setData("text/plain", chip.dataset.word || chip.textContent.trim());
    event.dataTransfer.effectAllowed = "copy";
  });
});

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

  const word = event.dataTransfer.getData("text/plain").trim();
  if (!word) {
    return;
  }

  const point = getCanvasPoint(event.clientX, event.clientY);
  createToken(word, point.x, point.y);
});

function getCanvasPoint(clientX, clientY) {
  const rect = canvas.getBoundingClientRect();
  return {
    x: clientX - rect.left,
    y: clientY - rect.top,
  };
}

function createToken(word, x, y) {
  const node = tokenTemplate.content.firstElementChild.cloneNode(true);
  node.querySelector(".label").textContent = word;
  node.dataset.word = word;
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
    (token) => token !== activeToken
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

async function combineTokens(first, second) {
  const firstWord = first.dataset.word;
  const secondWord = second.dataset.word;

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
    const resultWord = payload.result || `${firstWord}-${secondWord}`;

    const firstRect = first.getBoundingClientRect();
    const secondRect = second.getBoundingClientRect();
    const canvasRect = canvas.getBoundingClientRect();

    const midX = (firstRect.left + secondRect.left) / 2 - canvasRect.left;
    const midY = (firstRect.top + secondRect.top) / 2 - canvasRect.top;

    first.remove();
    second.remove();

    const newToken = createToken(resultWord, midX, midY);
    newToken.classList.add("combined");
    setTimeout(() => newToken.classList.remove("combined"), 500);
  } catch (error) {
    console.error(error);
  }
}
