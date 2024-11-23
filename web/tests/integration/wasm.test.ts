import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { beforeAll, describe, expect, it } from "vitest";
import createGomoku from "../../src/wasm/gomoku.mjs";
import { GomokuEngine } from "../../src/core/engine";
import type { Puzzle } from "../../src/core/types";

const puzzles: Puzzle[] = JSON.parse(
  readFileSync(resolve(import.meta.dirname, "../../../tests/puzzles/tactics.json"), "utf8"),
) as Puzzle[];

let engine: GomokuEngine;

beforeAll(async () => {
  const wasmBinary = readFileSync(resolve(import.meta.dirname, "../../src/wasm/gomoku.wasm"));
  const mod = await createGomoku({ wasmBinary: new Uint8Array(wasmBinary) });
  engine = new GomokuEngine(mod);
});

describe("C++20 Gomoku WebAssembly engine", () => {
  it("opens at board center on an empty 20x20 goban", () => {
    engine.init(20);
    const res = engine.think(1, 300, 8);
    expect(res.bestMove).toEqual({ x: 10, y: 10 });
  });

  it("handles play, undo, and win line detection", () => {
    engine.init(20);
    for (let x = 5; x < 10; x += 1) {
      expect(engine.play(x, 10, 1)).toBe(true);
    }
    const win = engine.winState();
    expect(win.winner).toBe(1);
    expect(win.line).toHaveLength(5);

    expect(engine.undo()).toBe(true);
    expect(engine.winState().winner).toBe(0);
  });

  it("executes raw Piskvork protocol commands through C++ Protocol", () => {
    expect(engine.protocolCommand("ABOUT\n")).toContain('name="pbrain-gomoku-ai"');
    expect(engine.protocolCommand("START 20\n").trim()).toBe("OK");
    expect(engine.protocolCommand("BEGIN\n").trim()).toBe("10,10");
    const reply = engine.protocolCommand("TURN 10,11\n").trim();
    expect(reply).toMatch(/^\d+,\d+$/);
    expect(engine.protocolCommand("UNKNOWN_CMD\n").trim()).toBe("UNKNOWN");
  });

  for (const puzzle of puzzles) {
    it(`solves tactical puzzle: ${puzzle.id}`, () => {
      engine.init(puzzle.boardSize);
      for (const s of puzzle.stones) {
        expect(engine.play(s.x, s.y, s.player)).toBe(true);
      }
      const res = engine.think(1, 1000, 10);
      expect(res.bestMove).not.toBeNull();
      const matched = puzzle.solutions.some(
        (sol) => sol.x === res.bestMove?.x && sol.y === res.bestMove?.y,
      );
      expect(matched).toBe(true);
    });
  }
});
