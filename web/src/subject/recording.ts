import type { RulesRecording } from "../core/types";

export type SubjectVerdict =
  | { readonly state: "verified"; readonly recording: RulesRecording }
  | { readonly state: "failed"; readonly recording: RulesRecording }
  | { readonly state: "other-commit"; readonly recording: RulesRecording; readonly buildCommit: string }
  | { readonly state: "unknown-build"; readonly recording: RulesRecording }
  | { readonly state: "missing" };

export function shortSha(sha: string): string {
  return sha.slice(0, 7);
}

export function isRulesRecording(value: unknown): value is RulesRecording {
  if (typeof value !== "object" || value === null) return false;
  const r = value as Record<string, unknown>;
  return (
    typeof r["commit"] === "string" &&
    typeof r["binary"] === "string" &&
    typeof r["windowsBinary"] === "string" &&
    Array.isArray(r["makefile"]) &&
    Array.isArray(r["linuxLibraries"]) &&
    Array.isArray(r["windowsLibraries"]) &&
    Array.isArray(r["headers"]) &&
    typeof r["peakRssMb"] === "number" &&
    typeof r["avgTurnMs"] === "number" &&
    typeof r["passed"] === "boolean"
  );
}

export function evaluateSubjectCheck(
  recording: RulesRecording | null,
  buildCommit: string | undefined,
): SubjectVerdict {
  if (recording === null) {
    return { state: "missing" };
  }
  if (!recording.passed) {
    return { state: "failed", recording };
  }
  if (!buildCommit || buildCommit === "unknown") {
    return { state: "unknown-build", recording };
  }
  if (recording.commit !== buildCommit) {
    return { state: "other-commit", recording, buildCommit };
  }
  return { state: "verified", recording };
}
