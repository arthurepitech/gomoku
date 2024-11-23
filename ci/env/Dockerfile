# Pinned Debian 13 CI environment for pbrain-gomoku-ai:
# native Linux g++ (C++20), MinGW-w64 cross-compiler for Windows .exe,
# binutils (readelf/objdump), valgrind, gcovr, python3 and uv.
FROM debian:trixie@sha256:3cda3ca472ce45507a5109c6a3907093e24d9ae67d55954c9a07a45665dafba2

COPY --from=ghcr.io/astral-sh/uv:0.12.17@sha256:10787c682e4184e4f290de1171fd4703dc63de99221f10fe1c99002ce7fa9acc /uv /uvx /usr/local/bin/

RUN apt-get update -qq \
    && apt-get install -y -qq --no-install-recommends \
        g++ g++-mingw-w64-x86-64 make binutils \
        valgrind gcovr python3 ca-certificates time \
    && rm -rf /var/lib/apt/lists/*

ENV LC_ALL=C.UTF-8 UV_PYTHON=/usr/bin/python3 UV_PYTHON_DOWNLOADS=never UV_LINK_MODE=copy
