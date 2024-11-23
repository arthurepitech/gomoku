import { createHash } from "node:crypto";
import { readFileSync, writeFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export interface SbomComponent {
  readonly name: string;
  readonly version: string;
  readonly licence: string;
  readonly url: string;
  readonly part: string;
  readonly purl: string;
}

const DNS_URL_NS = "6ba7b811-9dad-11d1-80b4-00c04fd430c8";
const APP_NAME = "gomoku-web";

export function deterministicUuid(input: string): string {
  const nsBytes = Buffer.from(DNS_URL_NS.replaceAll("-", ""), "hex");
  const digest = createHash("sha1").update(nsBytes).update(input).digest();
  digest[6] = ((digest[6] ?? 0) & 0x0f) | 0x50;
  digest[8] = ((digest[8] ?? 0) & 0x3f) | 0x80;
  const hex = digest.subarray(0, 16).toString("hex");
  return `${hex.slice(0, 8)}-${hex.slice(8, 12)}-${hex.slice(12, 16)}-${hex.slice(16, 20)}-${hex.slice(20)}`;
}

export function buildCycloneDx(components: readonly SbomComponent[], commit: string) {
  return {
    bomFormat: "CycloneDX",
    specVersion: "1.6",
    serialNumber: `urn:uuid:${deterministicUuid(`https://github.com/arthurepitech/gomoku/commit/${commit}`)}`,
    version: 1,
    metadata: {
      component: {
        type: "application",
        "bom-ref": APP_NAME,
        name: APP_NAME,
        version: commit,
        purl: `pkg:github/arthurepitech/gomoku@${commit}`,
      },
    },
    components: components.map((c) => ({
      type: "library",
      "bom-ref": c.purl,
      name: c.name,
      version: c.version,
      description: c.part,
      licenses: [{ expression: c.licence }],
      purl: c.purl,
      externalReferences: [{ type: "website", url: c.url }],
    })),
    dependencies: [{ ref: APP_NAME, dependsOn: components.map((c) => c.purl) }],
  };
}

function isSbomComponent(v: unknown): v is SbomComponent {
  if (typeof v !== "object" || v === null) return false;
  const o = v as Record<string, unknown>;
  return ["name", "version", "licence", "url", "part", "purl"].every((k) => typeof o[k] === "string");
}

function cli(inputPath?: string, outputPath?: string): void {
  if (!inputPath || !outputPath) {
    throw new Error("usage: node scripts/sbom.ts dist/third-party.json ../sbom.cdx.json");
  }
  const parsed: unknown = JSON.parse(readFileSync(inputPath, "utf8"));
  if (!Array.isArray(parsed) || parsed.length === 0 || !parsed.every(isSbomComponent)) {
    throw new Error(`${inputPath}: expected non-empty array of shipped components`);
  }
  const commit = process.env["GITHUB_SHA"] ?? "unknown";
  writeFileSync(outputPath, `${JSON.stringify(buildCycloneDx(parsed, commit), null, 2)}\n`, "utf8");
  console.log(`Generated ${outputPath} (${parsed.length} components)`);
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  cli(process.argv[2], process.argv[3]);
}
