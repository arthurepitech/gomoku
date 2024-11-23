import type { CellValue, PlayerId, SearchTelemetry, Stone, WinState } from "./types";
import type { WorkerRequest, WorkerRequestPayload, WorkerResponse } from "./worker";

export interface BoardStateSnapshot {
  readonly board: readonly CellValue[];
  readonly size: number;
  readonly moveCount: number;
  readonly win: WinState;
}

export class EngineClient {
  private readonly worker: Worker;
  private nextId = 1;
  private readonly pending = new Map<
    number,
    { resolve: (res: WorkerResponse) => void; reject: (err: Error) => void }
  >();

  constructor() {
    this.worker = new Worker(new URL("./worker.ts", import.meta.url), { type: "module" });
    this.worker.addEventListener("message", (event: MessageEvent<WorkerResponse>) => {
      const res = event.data;
      const entry = this.pending.get(res.id);
      if (!entry) return;
      this.pending.delete(res.id);
      if (res.ok) {
        entry.resolve(res);
      } else {
        entry.reject(new Error(res.error));
      }
    });
    this.worker.addEventListener("error", (event) => {
      const error = new Error(event.message || "WebAssembly worker failed");
      for (const entry of this.pending.values()) {
        entry.reject(error);
      }
      this.pending.clear();
    });
  }

  private call(req: WorkerRequestPayload): Promise<WorkerResponse> {
    const id = this.nextId++;
    return new Promise((resolve, reject) => {
      this.pending.set(id, { resolve, reject });
      this.worker.postMessage({ ...req, id } as WorkerRequest);
    });
  }

  async init(size = 20): Promise<BoardStateSnapshot> {
    const res = await this.call({ type: "init", size });
    if (!res.ok || !res.board || !res.win || res.size === undefined || res.moveCount === undefined) {
      throw new Error("Invalid init response");
    }
    return { board: res.board, size: res.size, moveCount: res.moveCount, win: res.win };
  }

  async load(size: number, stones: readonly Stone[]): Promise<BoardStateSnapshot> {
    const res = await this.call({ type: "load", size, stones });
    if (!res.ok || !res.board || !res.win || res.size === undefined || res.moveCount === undefined) {
      throw new Error("Invalid load response");
    }
    return { board: res.board, size: res.size, moveCount: res.moveCount, win: res.win };
  }

  async play(x: number, y: number, player: PlayerId): Promise<BoardStateSnapshot & { played: boolean }> {
    const res = await this.call({ type: "play", x, y, player });
    if (!res.ok || !res.board || !res.win || res.size === undefined || res.moveCount === undefined) {
      throw new Error("Invalid play response");
    }
    return {
      played: Boolean(res.played),
      board: res.board,
      size: res.size,
      moveCount: res.moveCount,
      win: res.win,
    };
  }

  async undo(count = 1): Promise<BoardStateSnapshot> {
    const res = await this.call({ type: "undo", count });
    if (!res.ok || !res.board || !res.win || res.size === undefined || res.moveCount === undefined) {
      throw new Error("Invalid undo response");
    }
    return { board: res.board, size: res.size, moveCount: res.moveCount, win: res.win };
  }

  async think(player: PlayerId, timeoutMs: number, maxDepth = 10): Promise<SearchTelemetry> {
    const res = await this.call({ type: "think", player, timeoutMs, maxDepth });
    if (!res.ok || !res.telemetry) {
      throw new Error("Invalid think response");
    }
    return res.telemetry;
  }

  async protocolCommand(command: string): Promise<string> {
    const res = await this.call({ type: "protocol", command });
    if (!res.ok || res.reply === undefined) {
      throw new Error("Invalid protocol response");
    }
    return res.reply;
  }

  dispose(): void {
    this.worker.terminate();
  }
}
