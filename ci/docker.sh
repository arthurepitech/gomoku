#!/bin/sh
# Runs a shell command inside the pinned Debian 13 CI image (ci/env/Dockerfile).
# Usage: sh ci/docker.sh 'make tests_run'
set -eu
root=$(cd "$(dirname "$0")/.." && pwd)
docker build -q -t gomoku-ci "$root/ci/env" > /dev/null
base=$(sed -n 's/^FROM \(debian[^ ]*\).*/\1/p' "$root/ci/env/Dockerfile")
commit=${GITHUB_SHA:-$(git -C "$root" rev-parse HEAD 2> /dev/null || echo unknown)}
exec docker run --rm --user "$(id -u):$(id -g)" --ulimit nofile=65536:65536 \
    -e HOME=/tmp -e CI="${CI:-}" \
    -e UV_CACHE_DIR=/work/build/uv-cache -e UV_PROJECT_ENVIRONMENT=/work/build/venv \
    -e GITHUB_SHA="$commit" -e CHECK_IMAGE="$base" -v "$root:/work" -w /work \
    gomoku-ci sh -c "$1"
