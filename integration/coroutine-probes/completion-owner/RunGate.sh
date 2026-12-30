#!/usr/bin/env bash
# Scoped exact installed model proof, not a production library API.
set -euo pipefail
umask 077
: "${WANG_GATE_COMPILER:?set exact absolute reviewed Wang compiler}"
[[ "$WANG_GATE_COMPILER" == /* && -x "$WANG_GATE_COMPILER" ]]
expected=1975465df82c77aa5a1f0f45088ec0c3f355f11a955b85b089da4dc1e821930b
[[ "$(shasum -a256 "$WANG_GATE_COMPILER" | cut -d' ' -f1)" == "$expected" ]]
root=$(cd "$(dirname "$0")" && pwd); repo=$(cd "$root/../../.." && pwd)
scratch=$(mktemp -d /tmp/wang-adk-completion.XXXXXX)
trap 'rm -rf -- "$scratch"' EXIT
mkdir "$scratch/consumer" "$scratch/consumer-home"
cp -R "$root/src" "$root/tests" "$root/wang.toml" "$root/CompletionModelPeer.py" "$scratch/consumer/"
# Only the exact reviewed committed ADK base; no copy of a local dirty tree or
# duplicated library implementation in this fixture. Git is maintainer custody.
git -C "$repo" show 8d9d490f58141d82a04d1b60163c6593a18b73a8:src/Lib.wang > "$scratch/ADK.base.wang"
[[ "$(shasum -a256 "$scratch/ADK.base.wang" | cut -d' ' -f1)" == 98669f5ca09bf158b9a0f40803a3a2f6d1c29383e945cf5836d6769c60f21f3c ]]
python3 -B - "$scratch/ADK.base.wang" "$root/OperationLedger.fragment.wang" "$scratch/consumer/tests/OperationDraft.wang" <<'PY'
import pathlib,sys
base,fragment,out=map(pathlib.Path,sys.argv[1:]);out.write_text(base.read_text().rstrip()+"\n\n"+fragment.read_text())
PY
[[ "$(shasum -a256 "$scratch/consumer/tests/OperationDraft.wang" | cut -d' ' -f1)" == 34dda99dbc521c08909a4f9c76171484565274c652e1e838f999e7c24cf46377 ]]
cd "$scratch/consumer"
HOME="$scratch/consumer-home" CWANG=0 GIT_TERMINAL_PROMPT=0 "$WANG_GATE_COMPILER" get . \
  --install Adk --commit 8d9d490f58141d82a04d1b60163c6593a18b73a8 \
  --install Ai --commit fb8a4df16ddcca99aa6eb3693f990cc36e5df5e9 \
  --install WangHttp --commit efa2511f6d8a63b89f3a1be14b043e4e487c2206 --reachable
cmp wang.lock "$root/wang.lock"
python3 "$scratch/consumer/CompletionModelPeer.py" "$WANG_GATE_COMPILER" "$@"
cmp wang.lock "$root/wang.lock"
[[ "$(shasum -a256 "$WANG_GATE_COMPILER" | cut -d' ' -f1)" == "$expected" ]]
