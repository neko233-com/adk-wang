---
name: adk-wang
description: "Build and run bounded Wang agents: tools, sessions and tool-calling loops over wang-ai."
---

<!-- wang-library-agent-skill:v1 -->
# adk-wang

Use the exact package API, not a guessed standard-library equivalent.

- Package: `adk-wang`, manifest version `0.1.0`, entry `src/Lib.wang`.
- Dependency: `ai` (`wang-ai`, branch `main`), pinned in `wang.lock`. The package also relies on builtin `jsonwire` and `utf8` for bounded JSON validation.
- Read `wang.toml`, `src/Lib.wang`, `README.md` and `docs/API.html` before implementing a consumer; exact signatures and limits live there. Relative imports are case-sensitive.
- For a new consumer, add both dependencies: `ai = { git = "https://github.com/neko233-com/wang-ai", branch = "main" }` and `adk = { git = "https://github.com/neko233-com/adk-wang", branch = "main" }`. Import with `import adk;` and keep the resolved lock.
- Own tests/examples in this repo import `../src/Lib.wang` as `Adk`.

## Choose the API

- Create: `NewAgent(name, model, instruction)`, `DefaultConfig()`, `NewSession(id)`.
- Tool declarations: `NewToolSpec(name, description, parametersJson)` then `BuildSchemas(specs).Json`; expose from `Toolset.Schemas()`.
- Dispatch: implement `Toolset.Call(name, argumentsJson) -> ToolResult`. Only declared names with bounded JSON-object arguments reach it.
- Run: `Run(agent, model, tools, session, userMessage, config)` for a new user turn, `Loop(...)` on existing history, `RunStream(...)`/`LoopStream(...)` with a `TextSink` to receive text deltas.
- Model adapter: implement `Model.Generate(bodyJson, sink) -> ai.ChatResponse`. Build requests are created by `ai.BuildChat`; parse responses with `ai.ParseChatResponse(body, maxBytes)` or assemble SSE tool calls with `ai.NewToolAssembler`.
- State: `SetState`/`GetState` (JSON text by literal key), `SaveSession`/`LoadSession` for turn-boundary persistence.

## Boundaries

- No network, credentials, logging or automatic authorization. A `Toolset` registration is the allowlist: declare only actions the caller may execute.
- Defaults: 8 model calls, 1024 completion tokens, 512 KiB request, 1 MiB response, 64 KiB argument budget, 64 KiB tool output. `MaxSteps` 1–64; tools ≤ 64; names `[A-Za-z0-9_-]{1,64}`; unique.
- Tool errors (invalid arguments, unknown tool, handler failure, oversized output) become `"Error: <code>"` tool messages and failed tool events; the loop continues so the model can recover. `MaxStepsExceeded`, model failures and non-stop finishes abort the run with `Ok: false` and all events so far.
- Not included: provider-specific options, retries, parallel tool execution, multi-agent composition, tokenizers/pricing.
- Wang ownership: do not store a handler/interface parameter into a field or container; pass `Model`/`Toolset`/`TextSink` as function or method parameters.

## Local validation

- Start with `wang check .`; run only the affected existing test group(s): `tests/Adk.test.wang`, `tests/Session.test.wang`.
- Example from repo root: `wang test tests/Adk.test.wang --strict -j 1` and `wang test tests/Adk.test.wang --strict --native -j 1` (likewise for `tests/Session.test.wang`).
- Run `wang run examples/OfflineDemo.wang`; regenerate public function docs with `wang run tools/GenerateApi.wang`.
- All fixtures are offline synthetic models/toolsets. Never claim real provider, TLS or network acceptance beyond actual evidence.
