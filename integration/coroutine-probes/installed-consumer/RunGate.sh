#!/usr/bin/env bash
# Exact public installed dependency graph only; all network peer activity loopback.
set -euo pipefail
umask 077
: "${WANG_GATE_COMPILER:?set exact absolute reviewed Wang compiler}"
[[ "$WANG_GATE_COMPILER" == /* && -x "$WANG_GATE_COMPILER" ]]
expected=09803fa81da7b752a2cfe614bfb803eafa09d39b3b8a08ba068ea1d35592686e
[[ "$(shasum -a256 "$WANG_GATE_COMPILER" | cut -d' ' -f1)" == "$expected" ]]
root=$(cd "$(dirname "$0")" && pwd)
scratch=$(mktemp -d /tmp/wang-adk-integrated.XXXXXX)
trap 'rm -rf -- "$scratch"' EXIT
mkdir "$scratch/consumer" "$scratch/consumer-home"
cp -R "$root/src" "$root/tests" "$root/wang.toml" "$root/AsyncModelPeer.py" "$scratch/consumer/"
cd "$scratch/consumer"
HOME="$scratch/consumer-home" CWANG=0 GIT_TERMINAL_PROMPT=0 "$WANG_GATE_COMPILER" get . \
  --install adk --commit ab241bfba28527ad8e6024661f7d3c4d0d8e3768 \
  --install ai --commit 8f399788638d2e9a82cd90e50114d86f3473a4e4 \
  --install http --commit 90d44885016b7192e294e630d5f50eeb5d052405 --reachable
cmp wang.lock "$root/wang.lock"
python3 "$scratch/consumer/AsyncModelPeer.py" "$WANG_GATE_COMPILER" "$@"
cmp wang.lock "$root/wang.lock"
[[ "$(shasum -a256 "$WANG_GATE_COMPILER" | cut -d' ' -f1)" == "$expected" ]]
