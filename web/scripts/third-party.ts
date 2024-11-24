import { existsSync, readFileSync, writeFileSync } from "node:fs";
import { join, resolve } from "node:path";
import type { Plugin } from "vite";

export interface ShippedComponent {
  readonly name: string;
  readonly version: string;
  readonly licence: string;
  readonly url: string;
  readonly part: string;
  readonly purl: string;
}

interface DeclaredEntry {
  readonly name: string;
  readonly version: string;
  readonly licence: string;
  readonly url: string;
  readonly part: string;
  readonly purl: string;
}

function escapeHtml(text: string): string {
  return text
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

function readNpmPackage(root: string, pkgName: string, part: string): ShippedComponent | null {
  const pkgPath = join(root, "node_modules", pkgName, "package.json");
  if (!existsSync(pkgPath)) return null;
  const manifest = JSON.parse(readFileSync(pkgPath, "utf8")) as {
    version?: string;
    license?: string;
    homepage?: string;
    repository?: string | { url?: string };
  };
  const version = manifest.version ?? "0.0.0";
  const licence = manifest.license ?? "UNKNOWN";
  const repo = typeof manifest.repository === "string" ? manifest.repository : manifest.repository?.url;
  const url = (manifest.homepage ?? repo ?? `https://www.npmjs.com/package/${pkgName}`)
    .replace(/^git\+/, "")
    .replace(/\.git$/, "");
  const purl = `pkg:npm/${pkgName.replace("@", "%40")}@${version}`;
  return { name: pkgName, version, licence, url, part, purl };
}

export function collectComponents(webRoot: string): ShippedComponent[] {
  const declaredPath = join(webRoot, "third-party", "components.json");
  const declared: DeclaredEntry[] = existsSync(declaredPath)
    ? (JSON.parse(readFileSync(declaredPath, "utf8")) as DeclaredEntry[])
    : [];

  const npmList: Array<[string, string]> = [
    ["@fontsource-variable/inter", "Inter Variable web font bundled in CSS"],
    ["@fontsource/jetbrains-mono", "JetBrains Mono web font bundled in CSS"],
  ];

  const components: ShippedComponent[] = [...declared];
  for (const [pkg, part] of npmList) {
    const info = readNpmPackage(webRoot, pkg, part);
    if (info) components.push(info);
  }
  return components.sort((a, b) => a.name.localeCompare(b.name));
}

export function renderThirdPartyMarkdown(components: readonly ShippedComponent[]): string {
  const lines = [
    "# Third-party software",
    "",
    "The native `pbrain-gomoku-ai` C++20 binary uses only the C++ standard library.",
    "The static web demo ships the following components:",
    "",
    "| Component | Licence | Role | Upstream |",
    "| --- | --- | --- | --- |",
  ];
  for (const c of components) {
    lines.push(`| ${c.name} | ${c.licence} | ${c.part} | ${c.url} |`);
  }
  lines.push("");
  return lines.join("\n");
}

function renderHtmlList(components: readonly ShippedComponent[]): string {
  const items = components.map(
    (c) =>
      `<li><a href="${escapeHtml(c.url)}" target="_blank" rel="noopener noreferrer">${escapeHtml(c.name)}</a>` +
      `<span class="tag">${escapeHtml(c.version)}</span>` +
      `<span class="tag tag--accent">${escapeHtml(c.licence)}</span>` +
      `<span>${escapeHtml(c.part)}</span></li>`,
  );
  return `<ul class="legal__list notice-list">${items.join("\n")}</ul>`;
}

export function thirdPartyPlugin(): Plugin {
  let rootDir = "";
  let outDir = "dist";

  return {
    name: "gomoku-third-party",
    configResolved(config) {
      rootDir = config.root;
      outDir = config.build.outDir;
    },
    transformIndexHtml: {
      order: "post",
      handler(html, ctx) {
        if (ctx.filename.endsWith("third-party.html")) {
          const components = collectComponents(rootDir);
          const devStyles = ctx.server ? '<link rel="stylesheet" href="/src/styles/main.css" />' : "<!-- stylesheets -->";
          return html
            .replace("<!-- stylesheets -->", devStyles)
            .replace("<!-- third-party -->", renderHtmlList(components));
        }
        return html;
      },
    },
    closeBundle() {
      const distDir = resolve(rootDir, outDir);
      const indexHtmlPath = join(distDir, "index.html");
      const thirdPartyHtmlPath = join(distDir, "third-party.html");
      if (existsSync(indexHtmlPath) && existsSync(thirdPartyHtmlPath)) {
        const indexHtml = readFileSync(indexHtmlPath, "utf8");
        const links = indexHtml.match(/<link rel="stylesheet"[^>]*>/g) ?? [];
        const tpHtml = readFileSync(thirdPartyHtmlPath, "utf8");
        writeFileSync(thirdPartyHtmlPath, tpHtml.replace("<!-- stylesheets -->", links.join("\n    ")), "utf8");
      }

      const components = collectComponents(rootDir);
      const distJson = join(distDir, "third-party.json");
      if (existsSync(distDir)) {
        writeFileSync(distJson, `${JSON.stringify(components, null, 2)}\n`, "utf8");
      }
      const mdPath = resolve(rootDir, "..", "THIRD-PARTY.md");
      const expectedMd = renderThirdPartyMarkdown(components);
      if (process.env["THIRD_PARTY_WRITE"] === "1" || !existsSync(mdPath)) {
        writeFileSync(mdPath, expectedMd, "utf8");
      } else {
        const current = readFileSync(mdPath, "utf8");
        if (current !== expectedMd) {
          throw new Error("THIRD-PARTY.md is out of date. Run `npm run third-party` in web/.");
        }
      }
    },
  };
}
