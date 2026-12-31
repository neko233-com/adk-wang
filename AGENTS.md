# adk-wang agent guidance

- Read [the repository skill](.agents/skills/adk-wang/SKILL.md) before changing or consuming this library. It contains API routing, bounds, and validation commands.
- Follow Wang canonical `const` / `var`, `@Test`, PascalCase names and exact import paths where the current compiler supports them.
- Prefer local incremental checks; reuse the configured shared dependency cache. Keep logs, temporary fixtures and generated build data out of commits.
- Update the skill when public APIs, failure semantics, dependencies, or verification commands change.
- Every `pub fn` in `src/Lib.wang` needs a `// @api <English> | <中文>` comment line directly above it; Run the existing API generator in an owned private copy with declared entry `tools/GenerateApi.wang` and `wang run .` to regenerate `docs/API.html`; restore the manifest. Current exact v3 scope rejects nested standalone entrypoints.
- Wang ownership: interface/class parameters cannot be stored into fields or containers (`E_BORROW_ESCAPE`); pass `Model`/`Toolset`/`TextSink`/`Policy` as parameters, and construct `OpenAiClient.Transport` from an owned value at the call site.
- In `wang test`, `Time.NowMs()` does not advance across `Time.SleepMs`; test backoff via `RetryDelayMs` instead of wall-clock duration.
- Version bumps are patch-only (`0.1.0` → `0.1.1`); do not jump minor versions in a single change.
- Do not share ordinary Model/Toolset/Policy interface/class captures across Task boundaries. `RunSerialBatch` is explicitly serial; `RunParallelBlocking` uses a coordinator-local trusted launcher and worker-owned adapters with bounded copied jobs/results. Never advertise this blocking-worker mode as coroutine scheduling. `RunParallel` is reserved for an actual coroutine-first API.
- `OperationLedger` is coordinator-local admission/accounting only. Owner IDs must be positive and non-reused; each admitted lease must receive an actual exactly-once terminal record, including failure/cancellation. Do not share mutable ledger/leases with workers, claim logical credits as physical RSS, or imply it implements `RunParallel`. The separate `integration/operation-ledger/ActualWbc.test.wang` fixture must run only in complete WBC (core completion-owner source/native parity is not claimed).
- `RunCoroutineTaskGroup` is WBC-only, no source/native or blocking/serial fallback. Source/launcher/sink stay coordinator-local; launcher returns one checked named async Task/timer promptly, receives copied request/token/channel, emits at most one bounded wire message, and never captures arbitrary mutable interfaces/classes or stores Task/Channel fields. Exact terminal owner controls cancellation/drain; no replay or provider-throughput claim. The integration/task-group fixture runs only in complete WBC.
- Library code performs no network I/O, logs no prompts/tool results/credentials and stores no API keys. Keep the core transport-agnostic.

<!-- wang-cwang-policy:v2 -->
## Native dependency policy

- Default validation and final acceptance for every official Wang library/feature, including optional TLS, H2, H3 and QUIC, require explicit `CWANG=0` with compiler-shipped verified target providers. No user-installed external archive, native library or C toolchain for official features. Prefer only affected VM/WBC or supported stock native tests.
- Never silently set `CWANG=1` or retry using a hosted toolchain after a stock failure. Unset transitional behavior or a link-only artifact is not proof of stock native execution. Report unsupported targets and actual gaps honestly.
- `CWANG=1` is restricted to an explicitly selected user-supplied foreign C ABI, dynamic library or external provider. Current official adapters that still need a separately supplied archive may have explicitly selected `CWANG=1` transitional compatibility receipts only; this is not final/default acceptance. Keep exact pins and do not broaden runtime/platform claims.
<!-- /wang-cwang-policy:v2 -->
