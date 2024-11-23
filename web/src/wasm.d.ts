export interface GomokuWasmModule {
  _malloc(size: number): number;
  _free(ptr: number): void;
  _gomoku_init(size: number): void;
  _gomoku_reset(): void;
  _gomoku_size(): number;
  _gomoku_play(x: number, y: number, player: number): number;
  _gomoku_undo(): number;
  _gomoku_cell(x: number, y: number): number;
  _gomoku_move_count(): number;
  _gomoku_winner(): number;
  _gomoku_win_x(index: number): number;
  _gomoku_win_y(index: number): number;
  _gomoku_think(player: number, timeoutMs: number, maxDepth: number): number;
  _gomoku_best_x(): number;
  _gomoku_best_y(): number;
  _gomoku_score(): number;
  _gomoku_depth(): number;
  _gomoku_nodes(): number;
  _gomoku_tt_hits(): number;
  _gomoku_elapsed_ms(): number;
  _gomoku_is_vcf(): number;
  _gomoku_pv_len(): number;
  _gomoku_pv_x(index: number): number;
  _gomoku_pv_y(index: number): number;
  _gomoku_heat_len(): number;
  _gomoku_heat_x(index: number): number;
  _gomoku_heat_y(index: number): number;
  _gomoku_heat_score(index: number): number;
  _gomoku_protocol_cmd(ptr: number): number;
  UTF8ToString(ptr: number): string;
  stringToUTF8(str: string, outPtr: number, maxBytesToWrite: number): void;
  lengthBytesUTF8(str: string): number;
}

declare module "*wasm/gomoku.mjs" {
  export default function createGomoku(options?: {
    wasmBinary?: Uint8Array;
  }): Promise<GomokuWasmModule>;
}
