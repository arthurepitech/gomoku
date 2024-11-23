import type { GomokuWasmModule } from "../wasm";

export default function createGomoku(options?: {
  wasmBinary?: Uint8Array;
}): Promise<GomokuWasmModule>;
