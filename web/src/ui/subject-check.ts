import { shortSha, type SubjectVerdict } from "../subject/recording";
import type { LibraryEntry, RulesRecording } from "../core/types";
import { h } from "./dom";

const ACTIONS_URL = "https://github.com/arthurepitech/gomoku/actions/workflows/ci.yml";

const BADGES: Record<SubjectVerdict["state"], string> = {
  verified: "Verified",
  failed: "Check failed",
  "other-commit": "Not this version",
  "unknown-build": "Not verified",
  missing: "Not recorded",
};

function reason(verdict: SubjectVerdict): string {
  switch (verdict.state) {
    case "verified":
      return `Recorded by CI on commit ${shortSha(verdict.recording.commit)}, the commit this site is built from.`;
    case "failed":
      return "The last recording found disallowed libraries, failing Makefile rules or resource limit overruns.";
    case "other-commit":
      return `This recording comes from commit ${shortSha(verdict.recording.commit)}, the site from commit ${shortSha(verdict.buildCommit)}: it does not prove this version.`;
    case "unknown-build":
      return `This site was built outside CI, so it cannot tell whether the recording of commit ${shortSha(verdict.recording.commit)} matches its code.`;
    case "missing":
      return "This build carries no recording of the check: it was built outside CI, or the recording could not be read.";
  }
}

function libItem(entry: LibraryEntry, targetLabel: string): HTMLElement {
  return h(
    "li",
    { class: `fn ${entry.authorized ? "fn--allowed" : "fn--refused"}` },
    h("code", { class: "fn__name" }, entry.name),
    h("span", { class: "fn__only" }, targetLabel),
    h("span", { class: "fn__verdict" }, entry.authorized ? "authorized" : "not authorized"),
  );
}

function builtMeta(r: RulesRecording): string {
  const image = r.image ? ` in ${r.image.split("@")[0]} (pinned by digest)` : "";
  return `${r.binary} and ${r.windowsBinary}, built with the project's Makefile on ${r.runner}${image}, ${r.compiler}.`;
}

function renderDetails(r: RulesRecording): HTMLElement[] {
  const totalLibs = r.linuxLibraries.length + r.windowsLibraries.length;
  const okLibs =
    r.linuxLibraries.filter((l) => l.authorized).length +
    r.windowsLibraries.filter((l) => l.authorized).length;

  return [
    h("p", { class: "check__meta" }, builtMeta(r)),
    h(
      "p",
      { class: "check__summary" },
      `${okLibs} of ${totalLibs} linked libraries authorized across Linux ELF and Windows PE; peak RSS ${r.peakRssMb.toFixed(1)} MB / ${r.memoryLimitMb} MB; average turn ${Math.round(r.avgTurnMs)} ms / ${r.turnLimitMs} ms.`,
    ),
    h(
      "ul",
      { class: "check__functions", "aria-label": "Linked libraries on Linux and Windows" },
      ...r.linuxLibraries.map((entry) => libItem(entry, "Linux ELF")),
      ...r.windowsLibraries.map((entry) => libItem(entry, "Windows PE")),
    ),
    h("h4", {}, "Makefile rules, each run in CI"),
    h(
      "ul",
      { class: "check__rules", "aria-label": "Makefile rules" },
      ...r.makefile.map((m) =>
        h(
          "li",
          { class: `fn ${m.works ? "fn--allowed" : "fn--refused"}` },
          h("code", { class: "fn__name" }, m.rule),
          h("span", { class: "fn__verdict" }, m.works ? "works" : "fails"),
        ),
      ),
    ),
    h("h4", {}, "Standard C++20 headers included by the source"),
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
      h("span", {}, reason(verdict)),
    ),
    ...(verdict.state === "missing" ? [] : renderDetails(verdict.recording)),
    verdict.state === "verified"
      ? null
      : h(
          "a",
          { class: "check__link", href: ACTIONS_URL, target: "_blank", rel: "noopener noreferrer" },
          "See the checks of the latest commits",
        ),
  );
}
