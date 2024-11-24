# ADR 0004: WebAssembly Compilation and Automated Subject Verification

## Context

The project showcase runs statically in the browser with no backend server, and must prove that the
published engine respects every Epitech B-AIA-500 rule on the exact commit being served.

## Decision

- Compile the production C++20 modules (`board`, `evaluator`, `tt`, `vcf`, `search`, `protocol`) to
  WebAssembly via a digest-pinned `emscripten/emsdk` container and execute them inside a dedicated
  Web Worker so the UI remains responsive during deep searches.
- Run `ci/check_subject.py` inside a digest-pinned Debian 13 CI container to build Linux and Windows
  binaries via the `Makefile`, audit dynamic library imports and C++ headers, measure RSS and move
  latency, and write `rules.json`.
- Bundle `rules.json` into the static Vite build so the site displays a live verified badge only
  when the recording commit matches `VITE_COMMIT`.
- Package `web/dist` in a `FROM scratch` OCI image (`ghcr.io/arthurepitech/gomoku-web`), scanned
  with Trivy, signed keyless with Sigstore Cosign, and attested with SLSA provenance and a
  CycloneDX 1.6 SBOM.

## Consequences

- Visitors play against the exact C++20 tournament engine, inspect its PV and threat heatmap, and
  send raw Piskvork commands directly to the compiled `Protocol` handler.
- Every compliance claim on the page is backed by verifiable CI artifacts.
