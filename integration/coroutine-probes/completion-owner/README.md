# Exact completion-owner coroutine model proof / 终态所有者协程模型组合

## Current canonical verification

Current canonical public graph: ADK `8d9d490f58141d82a04d1b60163c6593a18b73a8`, AI `fb8a4df16ddcca99aa6eb3693f990cc36e5df5e9`, HTTP `efa2511f6d8a63b89f3a1be14b043e4e487c2206`, exact v3 lock `81fcbc0134b8e3fa5cf3f81c909af04e43b4e2f8ff76afe8220f5c5c06bc9976`, strict current compiler `1975465df82c77aa5a1f0f45088ec0c3f355f11a955b85b089da4dc1e821930b`, CWANG=0 primary Mac WBC, exact acquired installed cache and no provider credentials/calls. The scripts now require these current canonical pins; previous receipt below is historical.

Actual five modes: good10/10 peak8 and good32 34/34 peak32 with refill before first; cancel8/8 (known7, unknown1); terminal panic10/10 (known9, unknown1); StopOnError8/8 (unknown8, skipped2). Each strict WBC 1/1, sampled own process thread rows7. This is scoped terminal-ledger proof, not production coroutine RunParallel.

## Historical exact verification

This is a **scoped integration fixture**, not a public ADK `RunParallel`,
production provider, complete tool loop or secure transport. Wang1.0.10
compiler SHA256 `286b2568e9837d3766715da2d1a9071a1aa927de1b814fcd240b52eb22fe1ec8`,
physical Mac arm64, strict complete WBC and `CWANG=0`. Exact three public v3
lock rows ADK ab241bf, AI8f399788, HTTP90d44885, lock
`6b5126d424a8fb3f536282cb569b16d6d2a0ba08e06d98d04d671f021fa597c0` unchanged.
The test combines only the exact committed ADK base
`fb3476e33b0858385a19ae3e96c35e3b66f52443da06d9646d0ae4ce7e0d2c9d`
and isolated ledger fragment `bdee58d9e68d709118095ea6f0ea2c6c1e694ae45ee4825ea01f1e6c8c9176eb`,
generated module `fd66c3966978788dfca207ca0f246baeb7a2dcc9719c6d935dba78d206042d80`;
no copied dirty/unpublished ADK source or duplicate production library.

Actual corrected core completion owner (public source `09316ec9ceb8802e816fc74713b581951a9864ea`) uses non-reused int64 IDs,
allocation-free `WaitNext` with named `Task.NoCompletion` sentinel,
`Status` discriminates Ready/Failed/Cancelled, exact once Ack, Close empty.
The worker channel is **supplementary payload only**. A worker panic or
cancel emits core terminal status even without payload: coordinator drains
exact owned handles, never blocks on a missing message or replays a request.
Each live job creates an independent session lazily; fixed worker/reorder slots
(8/16 or 32/64), logical active/result credits, first-slow refill until bounded
reorder window, output strictly input order and known usage accounted before
retention. Separate ModelAttempts and observed WireAttempts; no provider billing
or pre-spend guarantee. Actual core independently verified zero ordinary host
slot growth at 128/1024 refill operations; this downstream fixture does not
measure exact process heap, only its own logical ledger credits and sampled
process tree RSS.

| Mode | peer accepted/terminal | peak | next before first completes | known | unknown | skipped | sampled own process tree RSS KiB / thread rows |
|---|---:|---:|---|---:|---:|---:|---:|
| good | 10/10 | 8 | yes | 10 | 0 | 0 | 121664 / 10 |
| good32 | 34/34 | 32 | yes | 34 | 0 | 0 | 147328 / 10 |
| terminal panic, no payload | 10/10 | 8 | yes | 9 | 1 | 0 | 120000 / 10 |
| StopOnError cancels/drains | 8/8 | 8 | no further admission | 0 | 8 | 2 | 113712 / 10 |
| mixed truncation/accepted drop | 10/10 | 8 | yes | 8 | 2 | 0 | 120864 / 10 |
| cancellation | 8/8 | 8 | not applicable | 7 | 1 | 0 | 120144 / 10 |

All six distinct strict WBC cases actual, 0 unsupported/skipped test cases;
`skipped` table column is queued application input not dispatched. Independent
loopback peer verifies exact generated request JSON, unique IDs, no credential
header, interleaved split UTF-8 responses and no duplicate POST. Panic case
intentional missing payload; failure terminal admits next before slow first.
Stop case holds all remaining responses, observed error prevents any new
admission and exact active cancelled/drained. Only completely framed and valid
AI response appends assistant/session and known usage; malformed/truncated or
accepted disconnect produces no partial session and no replay. Every case
ends owner empty/closed and active/result logical credits zero. Peer and its
threads excluded from process samples; no isolated worker count or throughput
claim. No external endpoint, provider fee or real credentials.

Logical batch size and resident concurrency differ. Ledger draft has bounded
resident ring/free worker entries, not one Task/session per logical input.
Future ultra-large inputs need streaming/pull input/output and explicit root
memory quotas, not a million real allocated tasks. Current exact model fixture
covers 8/32 simultaneous only, not million live or unrestricted CPU/host
operations. New real secure async provider, cooperative connect/send/close,
owned binary handoff to coordinator and verified multi-step tool/policy state
remain open. This fixture still uses bounded explicit coordinator connect/send
and canonical parser on coordinator, never worker sleep or hidden blocking
adapter fallback. Existing synchronous `RunParallelBlocking` is separate.

Reproduce from a Git checkout containing the exact source history (Git and
Python are maintainer/test tools only):

```sh
WANG_GATE_COMPILER=/absolute/path/to/wang ./RunGate.sh panic
```

Omit mode for six small cases. Fresh private HOME exact Git acquisition, Git
network disabled after acquisition, only exact owned temporary directory
removed. The old pre-public Option wait compiler had a host-slot growth defect;
its functional observations are not the above corrected receipts.
