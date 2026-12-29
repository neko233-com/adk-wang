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
- Library code performs no network I/O, logs no prompts/tool results/credentials and stores no API keys. Keep the core transport-agnostic.

<!-- wang-cwang-policy:v2 -->
## Native dependency policy

- Default validation and final acceptance for every official Wang library/feature require the compiler-shipped verified target providers. Do not rely on user-installed external archives, native libraries or C toolchains for official features.
- Never silently set `CWANG=1` or retry using a hosted toolchain after a stock failure. Report unsupported targets and actual gaps honestly.
- Keep exact pins in `wang.lock` and do not broaden runtime/platform claims beyond actual evidence.
<!-- /wang-cwang-policy:v2 -->
