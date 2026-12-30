#!/usr/bin/env bash
# Exact public installed dependency graph only; all network peer activity loopback.
set -euo pipefail
umask 077
: "${WANG_GATE_COMPILER:?set exact absolute reviewed Wang compiler}"
[[ "$WANG_GATE_COMPILER" == /* && -x "$WANG_GATE_COMPILER" ]]
expected=1975465df82c77aa5a1f0f45088ec0c3f355f11a955b85b089da4dc1e821930b
[[ "$(shasum -a256 "$WANG_GATE_COMPILER" | cut -d' ' -f1)" == "$expected" ]]
root=$(cd "$(dirname "$0")" && pwd)
scratch=$(mktemp -d /tmp/wang-adk-integrated.XXXXXX)
trap 'rm -rf -- "$scratch"' EXIT
mkdir "$scratch/consumer" "$scratch/consumer-home"
cp -R "$root/src" "$root/tests" "$root/wang.toml" "$root/AsyncModelPeer.py" "$scratch/consumer/"
cd "$scratch/consumer"
HOME="$scratch/consumer-home" CWANG=0 GIT_TERMINAL_PROMPT=0 "$WANG_GATE_COMPILER" get . \
  --install Adk --commit 8d9d490f58141d82a04d1b60163c6593a18b73a8 \
  --install Ai --commit fb8a4df16ddcca99aa6eb3693f990cc36e5df5e9 \
  --install WangHttp --commit efa2511f6d8a63b89f3a1be14b043e4e487c2206 --reachable
cmp wang.lock "$root/wang.lock"
python3 "$scratch/consumer/AsyncModelPeer.py" "$WANG_GATE_COMPILER" "$@"
cmp wang.lock "$root/wang.lock"
[[ "$(shasum -a256 "$WANG_GATE_COMPILER" | cut -d' ' -f1)" == "$expected" ]]
