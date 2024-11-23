import createGomoku from "../wasm/gomoku.mjs";
import { GomokuEngine } from "./engine";
import type { CellValue, PlayerId, SearchTelemetry, Stone, WinState } from "./types";

export type WorkerRequestPayload =
  | { type: "init"; size: number }
  | { type: "load"; size: number; stones: readonly Stone[] }
  | { type: "play"; x: number; y: number; player: PlayerId }
  | { type: "undo"; count: number }
  | { type: "think"; player: PlayerId; timeoutMs: number; maxDepth: number }
  | { type: "protocol"; command: string };

export type WorkerRequest = WorkerRequestPayload & { id: number };

export type WorkerResponse =
  | {
      id: number;
      ok: true;
      board?: readonly CellValue[];
      size?: number;
      moveCount?: number;
      win?: WinState;
      played?: boolean;
      telemetry?: SearchTelemetry;
      reply?: string;
    }
  | {
      id: number;
      ok: false;
      error: string;
    };

let enginePromise: Promise<GomokuEngine> | null = null;

function getEngine(): Promise<GomokuEngine> {
  if (enginePromise !== null) {
    return enginePromise;
  }
  const created = createGomoku().then((mod) => {
    const eng = new GomokuEngine(mod);
    eng.init(20);
    return eng;
  });
  enginePromise = created;
  return created;
}

self.addEventListener("message", (event: MessageEvent<WorkerRequest>) => {
  const req = event.data;
  void (async () => {
    try {
      const eng = await getEngine();
      switch (req.type) {
        case "init": {
          eng.init(req.size);
          const msg: WorkerResponse = {
            id: req.id,
            ok: true,
            board: eng.snapshot(),
            size: eng.size(),
            moveCount: eng.moveCount(),
            win: eng.winState(),
          };
          self.postMessage(msg);
          break;
        }
        case "load": {
          eng.init(req.size);
          for (const s of req.stones) {
            eng.play(s.x, s.y, s.player);
          }
          const msg: WorkerResponse = {
            id: req.id,
            ok: true,
            board: eng.snapshot(),
            size: eng.size(),
            moveCount: eng.moveCount(),
            win: eng.winState(),
          };
          self.postMessage(msg);
          break;
        }
        case "play": {
          const played = eng.play(req.x, req.y, req.player);
          const msg: WorkerResponse = {
            id: req.id,
            ok: true,
            played,
            board: eng.snapshot(),
            size: eng.size(),
            moveCount: eng.moveCount(),
            win: eng.winState(),
          };
          self.postMessage(msg);
          break;
        }
        case "undo": {
          for (let i = 0; i < req.count; i += 1) {
            eng.undo();
          }
          const msg: WorkerResponse = {
            id: req.id,
            ok: true,
            board: eng.snapshot(),
            size: eng.size(),
            moveCount: eng.moveCount(),
            win: eng.winState(),
          };
          self.postMessage(msg);
          break;
        }
        case "think": {
          const telemetry = eng.think(req.player, req.timeoutMs, req.maxDepth);
          const msg: WorkerResponse = {
            id: req.id,
            ok: true,
            telemetry,
            board: eng.snapshot(),
            size: eng.size(),
            moveCount: eng.moveCount(),
            win: eng.winState(),
          };
          self.postMessage(msg);
          break;
        }
        case "protocol": {
          const reply = eng.protocolCommand(req.command);
          const msg: WorkerResponse = {
            id: req.id,
            ok: true,
            reply,
          };
          self.postMessage(msg);
          break;
        }
      }
    } catch (err) {
      const msg: WorkerResponse = {
        id: req.id,
        ok: false,
        error: err instanceof Error ? err.message : String(err),
      };
      self.postMessage(msg);
    }
  })();
});
