# Installed one-turn model coroutine composition / 已安装单轮模型协程组合

Actual strict WBC with Wang 1.0.10 compiler SHA
`09803fa81da7b752a2cfe614bfb803eafa09d39b3b8a08ba068ea1d35592686e`,
physical Mac arm64, `CWANG=0`. Explicit fresh private HOME acquisition,
exact three v3 rows in supplied `wang.lock` SHA256
`6b5126d424a8fb3f536282cb569b16d6d2a0ba08e06d98d04d671f021fa597c0`,
unchanged in every run. Git network disabled after acquisition; local
independent Python peer only, no paid provider, credentials, native fallback,
worker-per-request or external compiler. HTTP90d4488 separates the native-only
cooperative readiness cohort; the core's static-only opaque marker fix
removes previous E_VIRTUAL_SIGNATURE. Earlier raw/short probes remain scoped.

Peer verifies exact generated one-turn JSON request and unique logical job
IDs, gates first 8 or 32 before replies, releases a non-first result so the
next job is sent while first remains blocked. Response splits a UTF-8 Chinese
codepoint over separate TCP writes. Coroutine retains original 65537-byte
receive buffer across actual readiness suspensions, validates complete UTF-8,
returns a bounded explicitly tagged string to coordinator; no worker sleep.
Canonical HTTP `FinishBinaryFrame`, AI `ParseChatResponse` and ADK session
mutation run on coordinator. Only strictly framed synthetic known
successful results append the assistant and usage. Truncated body or missing
response yields no partial body/session entry, accepted POST never replays.
Cancellation is explicit `EC` terminal with false Join and successful owned
socket close; a cancelled task is not required to report successful Join.

| Mode | accepted/completed | peak in flight | next before first | known tokens | unknown | sampled aggregate process tree RSS KiB / thread rows |
|---|---:|---:|---|---:|---:|---:|
| good | 10/10 | 8 | yes | 50 | 0 | 116624 / 10 |
| good32 | 34/34 | 32 | yes | 170 | 0 | 140896 / 10 |
| mixed | 10/10 | 8 | yes | 40 | 2 | 115936 / 10 |
| cancel | 8/8 | 8 | not applicable | 35 | 1 | 115808 / 10 |

All 4 distinct strict WBC test executions pass (no unsupported/skipped). The
first three used the identical fixture before narrowing the cancellation
Join assertion; their non-cancel path remains success-only. Samples are
client CLI process and descendants, not isolated WBC workers, total peak
RSS bound, physical thread count or production throughput. Independent peer
excluded. Mixed and cancel count peer terminal connections, not successful
application responses. No production `RunParallel`, complete tool/policy
multi-step engine, async connect/send/close, TLS or provider retries here.
Small coordinator connect/send polls are explicit and finite (not on worker),
coordinator receives completion channel synchronously; production needs
bounded retained state, explicit task terminal notifications regardless of
worker error, core cooperative ownership and verified TLS steps. Existing
blocking adapter remains clearly separate.

Reproduce only on exact reviewed compiler, Python standard library and Git
for source acquisition/custody (maintainer tools, not user app runtime):

```sh
WANG_GATE_COMPILER=/absolute/path/to/wang ./RunGate.sh good32
```

Omit mode for all four small local cases. The script creates/removes only its
own private temporary directory. No hidden fallback or real provider.
