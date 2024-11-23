import type {
  CandidateHeat,
  CellValue,
  PlayerId,
  Point,
  SearchTelemetry,
  WinState,
} from "./types";
import type { GomokuWasmModule } from "../wasm";

export class GomokuEngine {
  private readonly mod: GomokuWasmModule;

  constructor(mod: GomokuWasmModule) {
    this.mod = mod;
  }

  init(size = 20): void {
    this.mod._gomoku_init(size);
  }

  reset(): void {
    this.mod._gomoku_reset();
  }

  size(): number {
    return this.mod._gomoku_size();
  }

  play(x: number, y: number, player: PlayerId): boolean {
    return this.mod._gomoku_play(x, y, player) === 1;
  }

  undo(): boolean {
    return this.mod._gomoku_undo() === 1;
  }

  cell(x: number, y: number): CellValue {
    return this.mod._gomoku_cell(x, y) as CellValue;
  }

  moveCount(): number {
    return this.mod._gomoku_move_count();
  }

  snapshot(): CellValue[] {
    const n = this.size();
    const out: CellValue[] = new Array<CellValue>(n * n);
    for (let y = 0; y < n; y += 1) {
      for (let x = 0; x < n; x += 1) {
        out[y * n + x] = this.cell(x, y);
      }
    }
    return out;
  }

  winState(): WinState {
    const winner = this.mod._gomoku_winner() as CellValue;
    if (winner === 0) {
      return { winner: 0, line: [] };
    }
    const line: Point[] = [];
    for (let i = 0; i < 5; i += 1) {
      const x = this.mod._gomoku_win_x(i);
      const y = this.mod._gomoku_win_y(i);
      if (x >= 0 && y >= 0) {
        line.push({ x, y });
      }
    }
    return { winner, line };
  }

  think(player: PlayerId, timeoutMs: number, maxDepth = 10): SearchTelemetry {
    const ok = this.mod._gomoku_think(player, timeoutMs, maxDepth) === 1;
    const bestMove: Point | null = ok
      ? { x: this.mod._gomoku_best_x(), y: this.mod._gomoku_best_y() }
      : null;

    const pvLen = this.mod._gomoku_pv_len();
    const pv: Point[] = [];
    for (let i = 0; i < pvLen; i += 1) {
      pv.push({ x: this.mod._gomoku_pv_x(i), y: this.mod._gomoku_pv_y(i) });
    }

    const heatLen = this.mod._gomoku_heat_len();
    const heatmap: CandidateHeat[] = [];
    for (let i = 0; i < heatLen; i += 1) {
      heatmap.push({
        x: this.mod._gomoku_heat_x(i),
        y: this.mod._gomoku_heat_y(i),
        score: this.mod._gomoku_heat_score(i),
      });
    }

    return {
      bestMove,
      score: this.mod._gomoku_score(),
      depth: this.mod._gomoku_depth(),
      nodes: this.mod._gomoku_nodes(),
      ttHits: this.mod._gomoku_tt_hits(),
      elapsedMs: this.mod._gomoku_elapsed_ms(),
      isVcf: this.mod._gomoku_is_vcf() === 1,
      pv,
      heatmap,
    };
  }

  protocolCommand(commandText: string): string {
    const byteLen = this.mod.lengthBytesUTF8(commandText) + 1;
    const ptr = this.mod._malloc(byteLen);
    if (ptr === 0) {
      throw new Error("WASM memory allocation failed");
    }
    try {
      this.mod.stringToUTF8(commandText, ptr, byteLen);
      const replyPtr = this.mod._gomoku_protocol_cmd(ptr);
      return this.mod.UTF8ToString(replyPtr);
    } finally {
      this.mod._free(ptr);
    }
  }
}
