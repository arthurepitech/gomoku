import { describe, expect, it } from "vitest";
import { buildCycloneDx, deterministicUuid } from "../../scripts/sbom";

describe("CycloneDX 1.6 SBOM generator", () => {
  it("produces deterministic UUIDv5 serial numbers", () => {
    const a = deterministicUuid("https://github.com/arthurepitech/gomoku/commit/abc");
    const b = deterministicUuid("https://github.com/arthurepitech/gomoku/commit/abc");
    const c = deterministicUuid("https://github.com/arthurepitech/gomoku/commit/def");
    expect(a).toBe(b);
    expect(a).not.toBe(c);
    expect(a).toMatch(/^[0-9a-f]{8}-[0-9a-f]{4}-5[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/);
  });

  it("outputs valid CycloneDX 1.6 structure", () => {
    const doc = buildCycloneDx(
      [
        {
          name: "Emscripten runtime",
          version: "7.0.1",
          licence: "MIT OR NCSA",
          url: "https://emscripten.org",
          part: "WASM glue",
          purl: "pkg:github/emscripten-core/emscripten@7.0.1",
        },
      ],
      "deadbeef",
    );
    expect(doc.bomFormat).toBe("CycloneDX");
    expect(doc.specVersion).toBe("1.6");
    expect(doc.serialNumber.startsWith("urn:uuid:")).toBe(true);
    expect(doc.components).toHaveLength(1);
    expect(doc.dependencies[0]?.dependsOn).toEqual(["pkg:github/emscripten-core/emscripten@7.0.1"]);
  });
});
