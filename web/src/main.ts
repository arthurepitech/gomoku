import "@fontsource-variable/inter";
import "@fontsource/jetbrains-mono/400.css";
import "@fontsource/jetbrains-mono/600.css";
import "./styles/main.css";

import { EngineClient, type BoardStateSnapshot } from "./core/client";
import type {
  EngineFigures,
  PlayerId,
  Point,
  Puzzle,
  RulesRecording,
  SearchTelemetry,
} from "./core/types";
import { evaluateSubjectCheck, isRulesRecording } from "./subject/recording";
import { createDropdown, createSwitch } from "./ui/controls";
import { h } from "./ui/dom";
import { GobanCanvas } from "./ui/goban";
import { renderSubjectCheck } from "./ui/subject-check";

type GameMode = "human-black" | "human-white" | "bot-vs-bot";

const generatedJson = import.meta.glob("./generated/*.json", { eager: true, import: "default" }) as Record<
  string,
  unknown
>;

function loadPuzzles(): Puzzle[] {
  const raw = generatedJson["./generated/tactics.json"];
  return Array.isArray(raw) ? (raw as Puzzle[]) : [];
}

function loadRecording(): RulesRecording | null {
  const raw = generatedJson["./generated/rules.json"];
  return isRulesRecording(raw) ? raw : null;
}

function loadEngineFigures(): EngineFigures | null {
  const raw = generatedJson["./generated/engine-figures.json"];
  if (typeof raw !== "object" || raw === null) return null;
  return raw as EngineFigures;
}

function formatScore(score: number, isVcf: boolean): string {
  if (isVcf || score >= 40_000_000) return "Forced Mate (VCF)";
  if (score <= -40_000_000) return "Opponent Mate";
  return score >= 0 ? `+${score.toLocaleString("en-US")}` : score.toLocaleString("en-US");
}

function hydrateFigures(figures: EngineFigures | null): void {
  if (!figures) return;
  const totalTests = figures.unitTests + figures.functionalTests + 17 + 15;
  const map: Record<string, string> = {
    "unit-tests": String(figures.unitTests),
    "functional-tests": String(figures.functionalTests),
    "tactical-puzzles": String(figures.tacticalPuzzles),
    "total-tests": String(totalTests),
    "coverage-lines": `${figures.coverageLines}%`,
    "coverage-branches": `${figures.coverageBranches}%`,
    "peak-rss": `${figures.peakRssMb.toFixed(1)} MB`,
    "avg-turn": `${Math.round(figures.avgTurnMs)} ms`,
  };
  for (const el of document.querySelectorAll<HTMLElement>("[data-figure]")) {
    const key = el.dataset["figure"];
    if (key && map[key] !== undefined) {
      el.textContent = map[key];
    }
  }
}

async function boot(): Promise<void> {
  hydrateFigures(loadEngineFigures());

  // 1. Subject rules check panel
  const checkHost = document.getElementById("subject-check-host");
  if (checkHost) {
    const verdict = evaluateSubjectCheck(loadRecording(), import.meta.env.VITE_COMMIT);
    checkHost.replaceChildren(renderSubjectCheck(verdict));
  }

  // 2. Interactive Gomoku arena
  const canvas = document.getElementById("goban-canvas") as HTMLCanvasElement | null;
  if (!canvas) return;

  const client = new EngineClient();
  const puzzles = loadPuzzles();

  let mode: GameMode = "human-black";
  let timeoutMs = 500;
  let showPv = true;
  let showHeatmap = false;
  let busy = false;
  let activePuzzle: Puzzle | null = null;
  let puzzleSolved = false;
  let puzzleHints: Point[] = [];
  let botLoopToken = 0;

  let snapshot: BoardStateSnapshot = {
    size: 20,
    board: new Array(400).fill(0),
    moveCount: 0,
    win: { winner: 0, line: [] },
  };
  let lastMove: Point | null = null;
  let moveHistory: Point[] = [];
  let telemetry: SearchTelemetry | null = null;

  const statusBanner = document.getElementById("game-status")!;
  const metricDepth = document.getElementById("metric-depth")!;
  const metricNodes = document.getElementById("metric-nodes")!;
  const metricTime = document.getElementById("metric-time")!;
  const metricScore = document.getElementById("metric-score")!;
  const pvLine = document.getElementById("metric-pv")!;
  const protocolLog = document.getElementById("protocol-log")!;
  const protocolForm = document.getElementById("protocol-form") as HTMLFormElement;
  const protocolInput = document.getElementById("protocol-input") as HTMLInputElement;
  const modeHost = document.getElementById("mode-dropdown-host")!;
  const timeHost = document.getElementById("time-dropdown-host")!;
  const undoBtn = document.getElementById("btn-undo") as HTMLButtonElement;
  const restartBtn = document.getElementById("btn-restart") as HTMLButtonElement;
  const solveBtn = document.getElementById("btn-ai-solve") as HTMLButtonElement;
  const pvHost = document.getElementById("toggle-pv-host")!;
  const heatHost = document.getElementById("toggle-heat-host")!;
  const puzzleListHost = document.getElementById("puzzle-list")!;
  const puzzleBanner = document.getElementById("puzzle-banner")!;

  const appendLog = (direction: "tx" | "rx", text: string): void => {
    const trimmed = text.trim();
    if (!trimmed) return;
    for (const line of trimmed.split("\n")) {
      const row = h(
        "div",
        { class: `wire-line wire-line--${direction}` },
        h("span", { class: "wire-line__tag" }, direction === "tx" ? ">>" : "<<"),
        h("code", {}, line),
      );
      protocolLog.append(row);
    }
    while (protocolLog.childElementCount > 40) {
      protocolLog.firstElementChild?.remove();
    }
    protocolLog.scrollTop = protocolLog.scrollHeight;
  };

  const currentTurnPlayer = (): PlayerId => (snapshot.moveCount % 2 === 0 ? 1 : 2);

  const isHumanTurn = (): boolean => {
    if (busy || snapshot.win.winner !== 0) return false;
    if (activePuzzle) return !puzzleSolved;
    if (mode === "bot-vs-bot") return false;
    const turn = currentTurnPlayer();
    return (mode === "human-black" && turn === 1) || (mode === "human-white" && turn === 2);
  };

  const syncUi = (): void => {
    goban.update({
      size: snapshot.size,
      board: snapshot.board,
      lastMove,
      hoverMove: null,
      activePlayer: activePuzzle ? 1 : currentTurnPlayer(),
      win: snapshot.win,
      pv: telemetry?.pv ?? [],
      heatmap: telemetry?.heatmap ?? [],
      showPv,
      showHeatmap,
      interactive: isHumanTurn(),
      puzzleHints,
    });

    undoBtn.disabled = busy || moveHistory.length === 0 || Boolean(activePuzzle);
    if (activePuzzle) {
      solveBtn.textContent = "Let AI solve";
      solveBtn.title = "Run the C++20 engine to solve this tactical puzzle";
      solveBtn.disabled = busy || puzzleSolved;
    } else {
      solveBtn.textContent = "Suggest move";
      solveBtn.title = "Ask the C++20 engine to pick and play the best move for your turn";
      solveBtn.disabled = busy || mode === "bot-vs-bot" || snapshot.win.winner !== 0 || snapshot.moveCount >= 400;
    }

    if (snapshot.win.winner !== 0) {
      const who = snapshot.win.winner === 1 ? "Black (P1)" : "White (P2)";
      statusBanner.textContent = `${who} wins with five in a row in ${snapshot.moveCount} moves.`;
      statusBanner.dataset["tone"] = "win";
    } else if (activePuzzle) {
      if (puzzleSolved) {
        statusBanner.textContent = `Solved: ${activePuzzle.title}.`;
        statusBanner.dataset["tone"] = "win";
      } else {
        statusBanner.textContent = `Puzzle: ${activePuzzle.title} — find Black's winning move.`;
        statusBanner.dataset["tone"] = "puzzle";
      }
    } else if (busy) {
      statusBanner.textContent = "Engine thinking in WebAssembly worker...";
      statusBanner.dataset["tone"] = "busy";
    } else {
      const turnLabel = currentTurnPlayer() === 1 ? "Black" : "White";
      statusBanner.textContent = `${turnLabel} to move · Move ${snapshot.moveCount + 1}`;
      statusBanner.dataset["tone"] = "ready";
    }

    if (telemetry) {
      const nps = telemetry.elapsedMs > 0 ? Math.round((telemetry.nodes * 1000) / telemetry.elapsedMs) : telemetry.nodes;
      metricDepth.textContent = telemetry.isVcf ? `VCF (${telemetry.depth})` : `d${telemetry.depth}`;
      metricNodes.textContent = `${telemetry.nodes.toLocaleString("en-US")} (${nps.toLocaleString("en-US")}/s)`;
      metricTime.textContent = `${telemetry.elapsedMs} ms`;
      metricScore.textContent = formatScore(telemetry.score, telemetry.isVcf);
      pvLine.textContent =
        telemetry.pv.length > 0
          ? telemetry.pv.map((p) => `(${p.x},${p.y})`).join(" → ")
          : "—";
    } else {
      metricDepth.textContent = "—";
      metricNodes.textContent = "—";
      metricTime.textContent = "—";
      metricScore.textContent = "—";
      pvLine.textContent = "—";
    }
  };

  const runAiMove = async (player: PlayerId): Promise<void> => {
    busy = true;
    syncUi();
    try {
      const res = await client.think(player, timeoutMs, 10);
      telemetry = res;
      if (res.bestMove) {
        snapshot = await client.play(res.bestMove.x, res.bestMove.y, player);
        lastMove = res.bestMove;
        moveHistory.push(res.bestMove);
        appendLog("rx", `${res.bestMove.x},${res.bestMove.y}`);
      }
    } finally {
      busy = false;
      syncUi();
    }
  };

  const runBotVsBot = async (token: number): Promise<void> => {
    while (token === botLoopToken && mode === "bot-vs-bot" && !activePuzzle && snapshot.win.winner === 0 && snapshot.moveCount < 400) {
      await runAiMove(currentTurnPlayer());
      await new Promise((r) => setTimeout(r, 120));
    }
  };

  const handleCellPlay = async (pt: Point): Promise<void> => {
    if (!isHumanTurn()) return;
    if (snapshot.board[pt.y * snapshot.size + pt.x] !== 0) return;

    if (activePuzzle) {
      const isRight = activePuzzle.solutions.some((s) => s.x === pt.x && s.y === pt.y);
      if (isRight) {
        snapshot = await client.play(pt.x, pt.y, 1);
        lastMove = pt;
        puzzleSolved = true;
        puzzleHints = [];
        puzzleBanner.textContent = `Correct! (${pt.x},${pt.y}) solves "${activePuzzle.title}".`;
        puzzleBanner.dataset["tone"] = "win";
        syncUi();
      } else {
        puzzleBanner.textContent = `(${pt.x},${pt.y}) misses the forcing continuation — try again or click "Let AI solve".`;
        puzzleBanner.dataset["tone"] = "warn";
      }
      return;
    }

    const humanPlayer = currentTurnPlayer();
    const res = await client.play(pt.x, pt.y, humanPlayer);
    if (!res.played) return;
    snapshot = res;
    lastMove = pt;
    moveHistory.push(pt);
    appendLog("tx", `TURN ${pt.x},${pt.y}`);
    syncUi();

    if (snapshot.win.winner === 0 && snapshot.moveCount < snapshot.size * snapshot.size) {
      await runAiMove(currentTurnPlayer());
    }
  };

  const goban = new GobanCanvas(
    canvas,
    {
      size: 20,
      board: snapshot.board,
      lastMove: null,
      hoverMove: null,
      activePlayer: 1,
      win: snapshot.win,
      pv: [],
      heatmap: [],
      showPv,
      showHeatmap,
      interactive: true,
      puzzleHints: [],
    },
    (pt) => void handleCellPlay(pt),
  );

  const startNewGame = async (): Promise<void> => {
    botLoopToken += 1;
    const myToken = botLoopToken;
    activePuzzle = null;
    puzzleSolved = false;
    puzzleHints = [];
    puzzleBanner.textContent = "Select any Epitech tactical puzzle below to test yourself or the C++ engine.";
    puzzleBanner.dataset["tone"] = "idle";
    for (const btn of puzzleListHost.querySelectorAll("button")) {
      btn.classList.remove("is-active");
    }

    telemetry = null;
    lastMove = null;
    moveHistory = [];
    snapshot = await client.init(20);
    appendLog("tx", "START 20");
    appendLog("rx", "OK");
    appendLog("tx", `INFO timeout_turn ${timeoutMs}`);
    syncUi();

    if (mode === "human-white") {
      appendLog("tx", "BEGIN");
      await runAiMove(1);
    } else if (mode === "bot-vs-bot") {
      appendLog("tx", "BEGIN");
      void runBotVsBot(myToken);
    }
  };

  const loadPuzzle = async (puzzle: Puzzle, activeBtn: HTMLButtonElement): Promise<void> => {
    botLoopToken += 1;
    activePuzzle = puzzle;
    puzzleSolved = false;
    puzzleHints = [];
    telemetry = null;
    moveHistory = [];
    lastMove = puzzle.stones.length > 0 ? puzzle.stones[puzzle.stones.length - 1]! : null;
    snapshot = await client.load(puzzle.boardSize, puzzle.stones);
    for (const btn of puzzleListHost.querySelectorAll("button")) {
      btn.classList.toggle("is-active", btn === activeBtn);
    }
    puzzleBanner.textContent = `${puzzle.category} · ${puzzle.description}`;
    puzzleBanner.dataset["tone"] = "puzzle";
    appendLog("tx", `BOARD (${puzzle.stones.length} stones — ${puzzle.id})`);
    syncUi();
    document.getElementById("play")?.scrollIntoView({ behavior: "smooth", block: "start" });
  };

  // Render tactical puzzle cards
  for (const puzzle of puzzles) {
    const btn = h(
      "button",
      { type: "button", class: "puzzle-card", "data-puzzle-id": puzzle.id },
      h("span", { class: "puzzle-card__meta" }, `${puzzle.category} · ${puzzle.difficulty}`),
      h("strong", { class: "puzzle-card__title" }, puzzle.title),
      h("span", { class: "puzzle-card__desc" }, puzzle.description),
    );
    btn.addEventListener("click", () => void loadPuzzle(puzzle, btn));
    puzzleListHost.append(btn);
  }

  const modeDropdown = createDropdown<GameMode>({
    id: "mode-select",
    labelId: "mode-label",
    initialValue: mode,
    options: [
      { value: "human-black", label: "Play as Black", badge: "First" },
      { value: "human-white", label: "Play as White", badge: "Second" },
      { value: "bot-vs-bot", label: "Bot vs Bot", badge: "Auto" },
    ],
    onChange: (next) => {
      mode = next;
      void startNewGame();
    },
  });
  modeHost.replaceChildren(modeDropdown.root);

  const timeDropdown = createDropdown<"150" | "500" | "1500" | "4500">({
    id: "time-select",
    labelId: "time-label",
    initialValue: "500",
    options: [
      { value: "150", label: "Instant", badge: "150 ms" },
      { value: "500", label: "Standard", badge: "500 ms" },
      { value: "1500", label: "Strong", badge: "1.5 s" },
      { value: "4500", label: "Tournament", badge: "4.5 s" },
    ],
    onChange: (next) => {
      timeoutMs = Number(next) || 500;
      appendLog("tx", `INFO timeout_turn ${timeoutMs}`);
    },
  });
  timeHost.replaceChildren(timeDropdown.root);

  const pvSwitch = createSwitch({
    id: "toggle-pv",
    label: "Principal variation",
    initialChecked: showPv,
    onChange: (checked) => {
      showPv = checked;
      syncUi();
    },
  });
  pvHost.replaceChildren(pvSwitch.button);

  const heatSwitch = createSwitch({
    id: "toggle-heat",
    label: "Threat heatmap",
    initialChecked: showHeatmap,
    onChange: (checked) => {
      showHeatmap = checked;
      syncUi();
    },
  });
  heatHost.replaceChildren(heatSwitch.button);

  restartBtn.addEventListener("click", () => void startNewGame());

  undoBtn.addEventListener("click", () => {
    void (async () => {
      if (busy || moveHistory.length === 0) return;
      const steps = mode === "bot-vs-bot" ? 1 : Math.min(2, moveHistory.length);
      for (let i = 0; i < steps; i += 1) {
        const popped = moveHistory.pop();
        if (popped) appendLog("tx", `TAKEBACK ${popped.x},${popped.y}`);
      }
      snapshot = await client.undo(steps);
      lastMove = moveHistory.length > 0 ? moveHistory[moveHistory.length - 1]! : null;
      telemetry = null;
      appendLog("rx", "OK");
      syncUi();
    })();
  });

  solveBtn.addEventListener("click", () => {
    void (async () => {
      if (busy) return;
      if (activePuzzle) {
        if (puzzleSolved) return;
        busy = true;
        syncUi();
        try {
          const res = await client.think(1, Math.max(timeoutMs, 800), 10);
          telemetry = res;
          if (res.bestMove) {
            snapshot = await client.play(res.bestMove.x, res.bestMove.y, 1);
            lastMove = res.bestMove;
            puzzleSolved = true;
            puzzleHints = [...activePuzzle.solutions];
            appendLog("rx", `${res.bestMove.x},${res.bestMove.y}`);
            puzzleBanner.textContent = `Engine played (${res.bestMove.x},${res.bestMove.y}) in ${res.elapsedMs} ms (${res.isVcf ? "VCF mate" : `depth ${res.depth}`}).`;
            puzzleBanner.dataset["tone"] = "win";
          }
        } finally {
          busy = false;
          syncUi();
        }
        return;
      }

      // Free play: ask the C++20 engine for the best move for the current player, play it, then reply.
      if (!isHumanTurn()) return;
      const humanPlayer = currentTurnPlayer();
      busy = true;
      syncUi();
      let playedSuggested = false;
      try {
        const suggestion = await client.think(humanPlayer, timeoutMs, 10);
        telemetry = suggestion;
        if (suggestion.bestMove) {
          const res = await client.play(suggestion.bestMove.x, suggestion.bestMove.y, humanPlayer);
          if (res.played) {
            snapshot = res;
            lastMove = suggestion.bestMove;
            moveHistory.push(suggestion.bestMove);
            appendLog("tx", `TURN ${suggestion.bestMove.x},${suggestion.bestMove.y}`);
            playedSuggested = true;
          }
        }
      } finally {
        busy = false;
        syncUi();
      }
      if (playedSuggested && snapshot.win.winner === 0 && snapshot.moveCount < snapshot.size * snapshot.size) {
        await runAiMove(currentTurnPlayer());
      }
    })();
  });

  // Raw Piskvork wire protocol console directly wired to C++ Protocol in WASM
  protocolForm.addEventListener("submit", (event) => {
    event.preventDefault();
    const raw = protocolInput.value.trim();
    if (!raw) return;
    protocolInput.value = "";
    appendLog("tx", raw);
    void client.protocolCommand(`${raw}\n`).then((reply) => {
      appendLog("rx", reply || "(no output)");
    });
  });

  // Boot handshake
  const aboutReply = await client.protocolCommand("ABOUT\n");
  appendLog("tx", "ABOUT");
  appendLog("rx", aboutReply);
  await startNewGame();
}

void boot();
