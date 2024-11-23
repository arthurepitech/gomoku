export type PlayerId = 1 | 2;
export type CellValue = 0 | PlayerId;

export interface Point {
  readonly x: number;
  readonly y: number;
}

export interface Stone extends Point {
  readonly player: PlayerId;
}

export interface CandidateHeat extends Point {
  readonly score: number;
}

export interface SearchTelemetry {
  readonly bestMove: Point | null;
  readonly score: number;
  readonly depth: number;
  readonly nodes: number;
  readonly ttHits: number;
  readonly elapsedMs: number;
  readonly isVcf: boolean;
  readonly pv: readonly Point[];
  readonly heatmap: readonly CandidateHeat[];
}

export interface WinState {
  readonly winner: CellValue;
  readonly line: readonly Point[];
}

export interface Puzzle {
  readonly id: string;
  readonly title: string;
  readonly category: string;
  readonly difficulty: string;
  readonly description: string;
  readonly boardSize: number;
  readonly stones: readonly Stone[];
  readonly solutions: readonly Point[];
}

export interface LibraryEntry {
  readonly name: string;
  readonly authorized: boolean;
}

export interface MakefileEntry {
  readonly rule: string;
  readonly works: boolean;
}

export interface RulesRecording {
  readonly commit: string;
  readonly image: string;
  readonly runner: string;
  readonly compiler: string;
  readonly binary: string;
  readonly windowsBinary: string;
  readonly makefile: readonly MakefileEntry[];
  readonly linuxLibraries: readonly LibraryEntry[];
  readonly windowsLibraries: readonly LibraryEntry[];
  readonly headers: readonly LibraryEntry[];
  readonly peakRssMb: number;
  readonly memoryLimitMb: number;
  readonly avgTurnMs: number;
  readonly turnLimitMs: number;
  readonly passed: boolean;
}

export interface EngineFigures {
  readonly unitTests: number;
  readonly functionalTests: number;
  readonly tacticalPuzzles: number;
  readonly coverageLines: number;
  readonly coverageBranches: number;
  readonly peakRssMb: number;
  readonly avgTurnMs: number;
}
