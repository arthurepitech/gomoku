import { shortSha, type SubjectVerdict } from "../subject/recording";
import type { LibraryEntry, RulesRecording } from "../core/types";
import { h } from "./dom";

const WORKFLOW_URL = "https://github.com/arthurepitech/gomoku/actions/workflows/ci.yml";

const BADGES: Record<SubjectVerdict["state"], string> = {
  verified: "Verified",
  failed: "Check failed",
  "other-commit": "Other commit",
  "unknown-build": "Local build",
  missing: "Not recorded",
};

function statusCopy(verdict: SubjectVerdict): string {
  switch (verdict.state) {
    case "verified":
      return `Recorded by CI on commit ${shortSha(verdict.recording.commit)}, the exact commit this site is built from.`;
    case "failed":
      return "The recorded check detected a disallowed library, failing Makefile target, or resource limit overrun.";
    case "other-commit":
      return `Recording is from commit ${shortSha(verdict.recording.commit)}, while this site was built from ${shortSha(verdict.buildCommit)}.`;
    case "unknown-build":
      return `Built outside CI against recording ${shortSha(verdict.recording.commit)}.`;
    case "missing":
      return "No CI recording bundled (local development build). Run CI or make check to populate rules.json.";
  }
}

function libChip(entry: LibraryEntry): HTMLElement {
  return h(
    "li",
    { class: `fn ${entry.authorized ? "fn--allowed" : "fn--refused"}` },
    h("code", { class: "fn__name" }, entry.name),
    h("span", { class: "fn__verdict" }, entry.authorized ? "standard" : "disallowed"),
  );
}

function renderDetails(r: RulesRecording): HTMLElement[] {
  const imageLabel = r.image ? ` in ${r.image.split("@")[0]} (pinned by digest)` : "";
  return [
    h(
      "p",
      { class: "check__meta" },
      `${r.binary} and ${r.windowsBinary}, compiled via Makefile on ${r.runner}${imageLabel} (${r.compiler}).`,
    ),
    h(
      "div",
      { class: "check__metrics" },
      h(
        "div",
        { class: "metric-pill" },
        h("span", { class: "metric-pill__label" }, "Peak RSS"),
        h("strong", {}, `${r.peakRssMb.toFixed(1)} MB / ${r.memoryLimitMb} MB`),
      ),
      h(
        "div",
        { class: "metric-pill" },
        h("span", { class: "metric-pill__label" }, "Avg Turn"),
        h("strong", {}, `${r.avgTurnMs.toFixed(0)} ms / ${r.turnLimitMs} ms`),
      ),
      h(
        "div",
        { class: "metric-pill" },
        h("span", { class: "metric-pill__label" }, "C++ Headers"),
        h("strong", {}, `${r.headers.length} standard headers`),
      ),
    ),
    h("h4", {}, "Makefile targets verified in CI"),
    h(
      "ul",
      { class: "check__rules", "aria-label": "Makefile rules" },
      ...r.makefile.map((m) =>
        h(
          "li",
          { class: `fn ${m.works ? "fn--allowed" : "fn--refused"}` },
          h("code", { class: "fn__name" }, `make ${m.rule}`),
          h("span", { class: "fn__verdict" }, m.works ? "passes" : "fails"),
        ),
      ),
    ),
    h("h4", {}, "Linux ELF dynamic libraries (readelf -d)"),
    h(
      "ul",
      { class: "check__functions", "aria-label": "Linux libraries" },
      ...r.linuxLibraries.map(libChip),
    ),
    h("h4", {}, "Windows PE DLL imports (MinGW-w64 cross-build)"),
    h(
      "ul",
      { class: "check__functions", "aria-label": "Windows libraries" },
      ...r.windowsLibraries.map(libChip),
    ),
    h("h4", {}, "Standard C++20 headers included"),
    h(
      "ul",
      { class: "tags", "aria-label": "Included standard headers" },
      ...r.headers.map((entry) => h("li", { class: "tag" }, `<${entry.name}>`)),
    ),
  ];
}

export function renderSubjectCheck(verdict: SubjectVerdict): HTMLElement {
  const tone = verdict.state === "verified" ? "ok" : verdict.state === "failed" ? "error" : "warn";
  return h(
    "div",
    { class: `check check--${tone}`, "data-state": verdict.state },
    h(
      "p",
      { class: "check__status" },
      h("span", { class: "check__badge" }, BADGES[verdict.state]),
      h("span", {}, statusCopy(verdict)),
    ),
    ...(verdict.state === "missing" ? [] : renderDetails(verdict.recording)),
    verdict.state === "verified"
      ? null
      : h(
          "a",
          { class: "check__link", href: WORKFLOW_URL, target: "_blank", rel: "noopener noreferrer" },
          "View CI workflow runs on GitHub",
        ),
  );
}
