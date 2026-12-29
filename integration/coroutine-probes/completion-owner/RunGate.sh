#!/usr/bin/env bash
# Scoped exact installed model proof, not a production library API.
set -euo pipefail
umask 077
: "${WANG_GATE_COMPILER:?set exact absolute reviewed Wang compiler}"
[[ "$WANG_GATE_COMPILER" == /* && -x "$WANG_GATE_COMPILER" ]]
expected=286b2568e9837d3766715da2d1a9071a1aa927de1b814fcd240b52eb22fe1ec8
[[ "$(shasum -a256 "$WANG_GATE_COMPILER" | cut -d' ' -f1)" == "$expected" ]]
root=$(cd "$(dirname "$0")" && pwd); repo=$(cd "$root/../../.." && pwd)
scratch=$(mktemp -d /tmp/wang-adk-completion.XXXXXX)
trap 'rm -rf -- "$scratch"' EXIT
mkdir "$scratch/consumer" "$scratch/consumer-home"
cp -R "$root/src" "$root/tests" "$root/wang.toml" "$root/CompletionModelPeer.py" "$scratch/consumer/"
# Only the exact reviewed committed ADK base; no copy of a local dirty tree or
# duplicated library implementation in this fixture. Git is maintainer custody.
git -C "$repo" show ab241bfba28527ad8e6024661f7d3c4d0d8e3768:src/Lib.wang > "$scratch/ADK.base.wang"
[[ "$(shasum -a256 "$scratch/ADK.base.wang" | cut -d' ' -f1)" == fb3476e33b0858385a19ae3e96c35e3b66f52443da06d9646d0ae4ce7e0d2c9d ]]
python3 -B - "$scratch/ADK.base.wang" "$root/OperationLedger.fragment.wang" "$scratch/consumer/tests/OperationDraft.wang" <<'PY'
import pathlib,sys
base,fragment,out=map(pathlib.Path,sys.argv[1:]);out.write_text(base.read_text().rstrip()+"\n\n"+fragment.read_text())
PY
[[ "$(shasum -a256 "$scratch/consumer/tests/OperationDraft.wang" | cut -d' ' -f1)" == fd66c3966978788dfca207ca0f246baeb7a2dcc9719c6d935dba78d206042d80 ]]
cd "$scratch/consumer"
HOME="$scratch/consumer-home" CWANG=0 GIT_TERMINAL_PROMPT=0 "$WANG_GATE_COMPILER" get . \
  --install adk --commit ab241bfba28527ad8e6024661f7d3c4d0d8e3768 \
  --install ai --commit 8f399788638d2e9a82cd90e50114d86f3473a4e4 \
  --install http --commit 90d44885016b7192e294e630d5f50eeb5d052405 --reachable
cmp wang.lock "$root/wang.lock"
python3 "$scratch/consumer/CompletionModelPeer.py" "$WANG_GATE_COMPILER" "$@"
cmp wang.lock "$root/wang.lock"
[[ "$(shasum -a256 "$WANG_GATE_COMPILER" | cut -d' ' -f1)" == "$expected" ]]
