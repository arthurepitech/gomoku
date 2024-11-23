# Third-party software

The native `pbrain-gomoku-ai` C++20 binary uses only the C++ standard library.
The static web demo ships the following components:

| Component | Licence | Role | Upstream |
| --- | --- | --- | --- |
| @fontsource-variable/inter | OFL-1.1 | Inter Variable web font bundled in CSS | https://fontsource.org/fonts/inter |
| @fontsource/jetbrains-mono | OFL-1.1 | JetBrains Mono web font bundled in CSS | https://fontsource.org/fonts/jetbrains-mono |
| Emscripten runtime | MIT OR NCSA | WebAssembly JS loader and C/C++ runtime glue compiled into gomoku.mjs | https://emscripten.org |
| LLVM libc++ & musl | Apache-2.0 WITH LLVM-exception AND MIT | C++20 standard library and C library linked into gomoku.wasm | https://llvm.org |
