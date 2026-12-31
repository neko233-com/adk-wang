---
name: adk-wang
description: "Build and run bounded Wang agents: tools, sessions, schema/policy guards, retries, budgets, streaming assembly, HTTP model adapter, explicit serial workflows and bounded blocking-worker batches over wang-ai."
---

# adk-wang

Use the exact package API, not a guessed standard-library equivalent.

- Package: `adk-wang`, manifest version `0.1.5` (Wang 1.1.0), entry `src/Lib.wang`.
- Dependency: `Ai` (`wang-ai`, branch `main`), exact pinned commit `fb8a4df16ddcca99aa6eb3693f990cc36e5df5e9` in v3 `wang.lock`.
- Reviewed source: `ab241bfba28527ad8e6024661f7d3c4d0d8e3768`. The package also relies on builtin `jsonwire` and `utf8` for bounded JSON validation.
- Read `wang.toml`, `src/Lib.wang`, `README.md` and `docs/API.html` before implementing a consumer; exact signatures and limits live there. Relative imports are case-sensitive.
- For a new consumer, add both dependencies: `Ai = { git = "https://github.com/neko233-com/wang-ai", branch = "main" }` and `Adk = { git = "https://github.com/neko233-com/adk-wang", branch = "main" }`. Import with `import Adk;` and keep the resolved lock.
- Own tests/examples in this repo import `../src/Lib.wang` as `Adk`.

## Choose the API

- Create: `NewAgent(name, model, instruction)`, `DefaultConfig()`, `DefaultRetryPolicy()`, `NewSession(id)`.
- Tool declarations: `NewToolSpec(name, description, parametersJson)` then `BuildSchemas(specs).Json`; expose from `Toolset.Schemas()`.
- Dispatch: implement `Toolset.Call(name, argumentsJson) -> ToolResult`. Only declared names with bounded JSON-object arguments that pass the schema subset (`type`, `nullable`, `enum`, `required`, `properties`, `additionalProperties: false`, `items`, `minItems`, `maxItems`, `minLength`, `maxLength`, `minimum`, `maximum`) reach it.
- Run: `Run(agent, model, tools, session, userMessage, config)` for a new user turn, `Loop(...)` on existing history, `RunStream(...)`/`LoopStream(...)` with a `TextSink` to receive text deltas.
- Guards: `RunGuarded`, `LoopGuarded`, `RunStreamGuarded`, `LoopStreamGuarded` take a `Policy` (`CheckModel(bodyJson)`, `CheckTool(name, argumentsJson)` returning `PolicyDecision { Allow, Code }`). Model denial aborts with the policy code (`ModelDenied` fallback); tool denial becomes `"Error: <code or ToolDenied>"` and the loop continues.
- Resilience: `RunConfig.Retry` (`MaxAttempts` 1–8, `BaseDelayMs`, `MaxDelayMs`, `RetryMode` `"none"|"transient"|"list"|"all"`, `RetryCodes` CSV) retries `Model.Generate` failures only, records `"retry"` events, sleeps `RetryDelayMs(policy, attempt)`; `MaxTotalTokens`, `MaxToolCalls`, `MaxContextMessages` bound tokens, handler invocations and per-request context (trims oldest complete user turns from the request only).
- Streaming: `NewStreamAssembler(...)`/`DefaultStreamAssembler()`, `FeedAssembler(state, chunk, sink)`, `FinishAssembler(state)` produce a validated `ai.ChatResponse` with assembled `tool_calls`; use inside a `Model` adapter.
- Model adapters: implement `Model.Generate(bodyJson, sink) -> ai.ChatResponse`, or use `new OpenAiClient { Transport: ..., Url: ..., ApiKey: ..., MaxResponseBytes: ... }` with a caller-supplied `HttpTransport.Post(url, headers, body) -> HttpReply`. Construction must pass an owned transport value (not a function parameter).
- Multi-agent: `RunSequential(agents, model, tools, session, input, config)` runs 1–32 agents in order on one session, feeding each stage the previous final text.
- Batches: `NewParallelTask`, `DefaultParallelConfig`; `RunSerialBatch` / `RunSerialBatchGuarded` explicitly preserve shared stateful sequential execution (old serial `RunParallel` names removed). `RunParallelBlocking(tasks, launcher, config, parallel)` uses a trusted coordinator-local `BlockingParallelLauncher.Launch(token, copiedRequest, reply)` returning exactly one direct scoped Task; worker owns adapters and sends one response from `ExecuteBlockingParallelJob`. Batch cap1–1,000,000, independent active job cap1–64 (default8), per-wave cooperative deadline1–60,000ms, bounded request/outcome/retention; drain admitted wave, then StopOnError prevents later wave, no batch replay. No arbitrary interface capture, no parked coroutine claim. `RunParallel` reserved for real coroutine-first API. See docs/ParallelBlocking.md.
- Coordinator primitives: `NewOperationLedger`, `TryAdmit`, `Complete`, `TakeOrdered`, `RequestCancel`, `TakeCancelTargets`, `Snapshot`. Caller supplies a positive non-reused owner identity, actual terminal notification and exact Task/resource draining; do not share mutable ledger/lease across worker captures. 1M logical inputs, <=256 resident and <=512 reorder slots, <=64MiB each logical budget, no fake `RunParallel`. See [docs/OperationLedger.md](../../../docs/OperationLedger.md).
- `RunCoroutineTaskGroup` (WBC only): checked completion-owner task coordination, lazy `CoroutineTaskSource.Read`, trusted coordinator-local `CoroutineTaskLauncher.Launch(token,index,request,reply)` returning one checked resumable Task/timer, scalar `CoroutineTaskSink.Publish` ordered delivery. Use copied reply `EncodeCoroutineTaskReply` shape and bounded `TrySend`. No Task/Channel class fields in workers, arbitrary mutable captures or synchronous launcher work; one exact result or terminal missing-payload failure, explicit cancel/timeout/drain. See [docs/CoroutineTaskGroup.md](../../../docs/CoroutineTaskGroup.md). Not complete Model/Toolset RunParallel or source/native fallback.
- State/persistence: `SetState`/`GetState` (JSON text by literal key), `SaveSession`/`LoadSession`/`CloneSession` (versioned JSON, `"version": 1`).
- Telemetry: `RunResult` carries `FinishReason`/`DurationMs`; `EventJson(event)` and `ResultJson(result)` render JSON (content included — caller redacts).

## Boundaries

- Core performs no network, credentials, logging or automatic authorization. `OpenAiClient` only calls the injected `HttpTransport`; a `Toolset` registration is the allowlist, with `Policy` as an optional veto.
- Defaults: 8 model steps, 1024 completion tokens, 512 KiB request, 1 MiB response, 64 KiB argument budget, 64 KiB tool output, unlimited tokens, 128 tool calls, 200 context messages, single-attempt retry. `MaxSteps` 1–64; tools ≤ 64; names `[A-Za-z0-9_-]{1,64}`; unique.
- Dispatch order: bounded JSON object → declared name → schema validation (`SchemaValidationFailed`) → policy (`Policy.CheckTool`) → tool-call budget (`ToolCallBudgetExceeded`) → `Toolset.Call`. Tool errors become `"Error: <code>"` tool messages and failed tool events; the loop continues so the model can recover. `MaxStepsExceeded`, `TokenBudgetExceeded`, `ToolCallBudgetExceeded`, exhausted model failures and non-stop finishes abort with `Ok: false` and all events so far.
- Not included: provider-specific options, parallel tool execution, tokenizers/pricing, async schedulers, true multi-threaded execution of injected `Model`/`Toolset` handlers.
- Versioning: patch-only bumps (e.g. `0.1.0` → `0.1.1`); never jump minor versions in one change.
- Wang ownership: do not store a handler/interface parameter into a field or container; pass `Model`/`Toolset`/`TextSink`/`Policy` as function or method parameters.
- Test-host note: in `wang test`, `Time.NowMs()` does not advance across `Time.SleepMs`; assert backoff via `RetryDelayMs` rather than wall-clock durations.

## Local validation

- Start with `wang check .`; run only the affected existing test group(s): `tests/Adk.test.wang`, `tests/Session.test.wang`, `tests/Streaming.test.wang`, `tests/Resilience.test.wang`, `tests/Parallel.test.wang`, `tests/ActualParallel.test.wang` (stock VM/WBC/native).
- Example from repo root: `wang test tests/Resilience.test.wang --strict -j 1` and `wang test tests/Resilience.test.wang --strict --native -j 1` (likewise for the other groups).
- Run `wang run examples/OfflineDemo.wang`; regenerate public function docs with `wang run tools/GenerateApi.wang` (every `pub fn` needs a `// @api <English> | <中文>` comment line directly above it); run `wang format .` before committing.
- Ledger: `CWANG=0 wang test tests/OperationLedger.test.wang --strict -j 1` (also `--wbc` and `--native`). Separate WBC-only actual completion owner: `CWANG=0 wang test integration/operation-ledger/ActualWbc.test.wang --strict --wbc --wbc-timeout-ms 3000 -j 1`. Actual Wang 1.1.0 pure ledger 4/4 each VM/WBC/native and WBC owner refill-before-first/cancel-drain 1/1. Do not run that WBC-only fixture via source/native or claim full async ADK.
- Task group only in complete WBC: `CWANG=0 wang test integration/task-group/ActualWbc.test.wang --strict --wbc --wbc-timeout-ms 3000 -j 1`. Actual installed Wang 1.1.0 exact pinned Ai source network-free local override 3/3 mock timers, no independent install proof or provider/native coroutine claim. Early Task class field refused; final worker-owned local timers only.
- All fixtures are offline synthetic models/toolsets/HTTP transports. Never claim real provider, TLS or network acceptance beyond actual evidence.
- Accounting v2: preserve known logical Steps, ModelAttempts (Generate invocations, not guaranteed wire calls or charges), prompt/completion/total token subtotals even when result/retained content discarded. AttemptsComplete false for dispatched missing/malformed/cancelled worker; UsageComplete false for absent/invalid usage, UsageOverflow explicit checked aggregate known subtotal without wrap/saturation and stop admission. MaxTotalTokens is a post-response threshold, not a spend cap. Actual affected6/6 each VM/WBC/native; targeted legacy retry/telemetry/sequential/serial VM5/5. No real provider, no coroutine or continuous-refill claim.

- Custom successful Model response canonical `ai.ValidateChatResponse` (AI exact ac668ff1e23ba8683e350828dcd433d1b7c57ad2) before session/tool dispatch; empty stop and failed append explicit failure, malformed session refuses before model, known usage/attempts preserved, blank failure code never retries. Strict fresh lock413ca291 unchanged, exact compiler286b VM/WBC/native new2/2 each + four adjacent valid/partial/budget/streaming/tool cases (two each VM/WBC). No provider call.

- Current canonical `Adk` / `Ai` source (AI exact `fb8a4df16ddcca99aa6eb3693f990cc36e5df5e9`) strict ownership and source VM 61/61 on primary compiler `1975465df82c`, CWANG=0. Historical probe receipts remain version-bound, not full coroutine ADK.

- Canonical current scoped WBC probes (exact Adk8d9d490/Ai fb8a4df/WangHttp efa2511): completion owner actual good8/32, cancel, terminal panic, StopOnError (5/5); installed consumer actual good8 (1/1), real local overlap/refill before first, sampled7 thread rows. These are independent synthetic operation probes, not the full public async ADK API or provider calls; see precise receipts.
