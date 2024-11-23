import { existsSync, readFileSync } from "node:fs";
import { resolve } from "node:path";

const WEB_ROOT = resolve(import.meta.dirname, "..");
const REPO_ROOT = resolve(WEB_ROOT, "..");

function assertPositiveInt(name: string, value: unknown): number {
  if (typeof value !== "number" || !Number.isInteger(value) || value <= 0) {
    throw new Error(`Expected positive integer for ${name}, got ${String(value)}`);
  }
  return value;
}

function main(): void {
  const figuresPath = resolve(WEB_ROOT, "src/generated/engine-figures.json");
  const rulesPath = resolve(WEB_ROOT, "src/generated/rules.json");
  const puzzlesPath = resolve(REPO_ROOT, "tests/puzzles/tactics.json");

  const puzzles = JSON.parse(readFileSync(puzzlesPath, "utf8")) as unknown[];
  if (puzzles.length < 10) {
    throw new Error(`Expected at least 10 tactical puzzles, got ${puzzles.length}`);
  }

  if (existsSync(figuresPath)) {
    const figures = JSON.parse(readFileSync(figuresPath, "utf8")) as Record<string, unknown>;
    const unitTests = assertPositiveInt("unitTests", figures["unitTests"]);
    const functionalTests = assertPositiveInt("functionalTests", figures["functionalTests"]);
    const tacticalPuzzles = assertPositiveInt("tacticalPuzzles", figures["tacticalPuzzles"]);
    if (tacticalPuzzles !== puzzles.length) {
      throw new Error(`tacticalPuzzles mismatch: ${tacticalPuzzles} != ${puzzles.length}`);
    }
    console.log(`Verified engine figures: unit=${unitTests}, functional=${functionalTests}, puzzles=${tacticalPuzzles}`);
  }

  if (existsSync(rulesPath)) {
    const rules = JSON.parse(readFileSync(rulesPath, "utf8")) as { passed?: boolean; peakRssMb?: number };
    if (!rules.passed) {
      throw new Error("rules.json reports subject compliance check failed");
    }
    if (typeof rules.peakRssMb !== "number" || rules.peakRssMb >= 70) {
      throw new Error(`Peak RSS ${String(rules.peakRssMb)} MB exceeds 70 MB limit`);
    }
    console.log(`Verified rules.json: passed=true, peakRssMb=${rules.peakRssMb}`);
  }

  console.log("All web figures verified.");
}

main();
