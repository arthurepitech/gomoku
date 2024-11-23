import { describe, expect, it } from "vitest";
import { evaluateSubjectCheck, isRulesRecording, shortSha } from "../../src/subject/recording";
import type { RulesRecording } from "../../src/core/types";

const SAMPLE_RECORDING: RulesRecording = {
  commit: "abcdef1234567890",
  image: "debian:trixie@sha256:1234",
  runner: "Linux x86_64",
  compiler: "g++ 14",
  binary: "pbrain-gomoku-ai",
  windowsBinary: "pbrain-gomoku-ai.exe",
  makefile: [{ rule: "all", works: true }],
  linuxLibraries: [{ name: "libc.so.6", authorized: true }],
  windowsLibraries: [{ name: "KERNEL32.dll", authorized: true }],
  headers: [{ name: "array", authorized: true }],
  peakRssMb: 19.5,
  memoryLimitMb: 70,
  avgTurnMs: 120,
  turnLimitMs: 5000,
  passed: true,
};

describe("subject recording evaluation", () => {
  it("validates shape and formats short sha", () => {
    expect(isRulesRecording(SAMPLE_RECORDING)).toBe(true);
    expect(isRulesRecording(null)).toBe(false);
    expect(shortSha("abcdef1234567890")).toBe("abcdef1");
  });

  it("marks verified only when commit matches and check passed", () => {
    expect(evaluateSubjectCheck(SAMPLE_RECORDING, "abcdef1234567890").state).toBe("verified");
    expect(evaluateSubjectCheck(SAMPLE_RECORDING, "9999999999999999").state).toBe("other-commit");
    expect(evaluateSubjectCheck(SAMPLE_RECORDING, undefined).state).toBe("unknown-build");
    expect(evaluateSubjectCheck(null, "abcdef1234567890").state).toBe("missing");
    expect(evaluateSubjectCheck({ ...SAMPLE_RECORDING, passed: false }, "abcdef1234567890").state).toBe(
      "failed",
    );
  });
});
