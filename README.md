# adk-wang

English | [简体中文](README-CN.md) | [Generated API](docs/API.html)

A bounded, production-oriented Agent Development Kit (ADK) in Wang, layered on
[wang-ai](https://github.com/neko233-com/wang-ai). It wires the Chat
Completions protocol into a runnable tool-calling loop with agents, tool
declarations, JSON-Schema-guarded arguments, policy hooks, retries with capped
backoff, token/tool/context budgets, SSE stream assembly, an OpenAI-compatible
HTTP adapter, sequential multi-agent workflows and bounded operation coordination.

The core library performs no network I/O, stores no API keys and logs nothing:
callers inject `Model`, `Toolset`, `TextSink` and (optionally) `Policy`. The
only networked piece is the `OpenAiClient` adapter, and it only calls a
caller-supplied `HttpTransport`.

## Dependency

```toml
[dependencies]
Ai = { git = "https://github.com/neko233-com/wang-ai", branch = "main" }
Adk = { git = "https://github.com/neko233-com/adk-wang", branch = "main" }
```

Import with `import Adk;` inside a consumer package (this repository uses
`import "../src/Lib.wang" as Adk;` in its own tests and examples). Keep the
checked-in `wang.lock` pinned when you install a release.

## Quick start

See [`examples/OfflineDemo.wang`](examples/OfflineDemo.wang) for a complete,
runnable scripted example.

```wang
class Tools implements adk.Toolset {
    fn Schemas() -> string {
        const specs: List<adk.ToolSpec> = List.New();
        specs.Push(adk.NewToolSpec("add", "Add two integers", r#"{"type":"object","properties":{"a":{"type":"integer"},"b":{"type":"integer"}},"required":["a","b"],"additionalProperties":false}"#));
        return adk.BuildSchemas(specs).Json;
    }
    fn Call(name: string, argumentsJson: string) -> adk.ToolResult {
        if (name == "add") {
            const args = Json.Parse(argumentsJson);
            const sum = Json.AsI64(Json.Get(args, "a")) + Json.AsI64(Json.Get(args, "b"));
            return new adk.ToolResult { Ok: true, Content: ToString(sum), Error: "" };
        }
        return new adk.ToolResult { Ok: false, Content: "", Error: "UnknownTool" };
    }
}

fn main() {
    const agent = adk.NewAgent("assistant", "provider/model", "Use tools when needed.");
    const config = adk.DefaultConfig();
    config.Retry.MaxAttempts = 3; // transient failures only by default
    const session = adk.NewSession("chat-1");
    // model implements adk.Model (see OpenAiClient below for a ready adapter)
    const result = adk.Run(agent, new OpenAiModel {}, new Tools {}, session, "What is 2 + 3?", config);
    Assert(result.Ok);
    Io.Println(result.Text);
}
```

Wiring the OpenAI-compatible adapter and the SSE assembler:

```wang
// transport implements adk.HttpTransport.Post(url, headers, body) -> HttpReply
const client = new adk.OpenAiClient {
    Transport: new MyTransport {},
    Url: "https://api.example.com/v1/chat/completions",
    ApiKey: apiKey,
    MaxResponseBytes: 1048576,
};

// For an SSE stream: feed raw chunks into the assembler, then Finish.
const assembler = adk.DefaultStreamAssembler();
Assert(adk.FeedAssembler(assembler, chunkBytes, sink));
const assembled = adk.FinishAssembler(assembler);
if (assembled.Ok) { return assembled.Response; }
```

## Public API

| Item | Purpose |
| --- | --- |
| `NewAgent(name, model, instruction)` | Create an agent; `MaxSteps` 0 defers to `RunConfig.MaxSteps`. |
| `DefaultConfig()` | 8 model steps, 1024 completion tokens, 512 KiB request, 1 MiB response, 64 KiB arguments, 64 KiB tool output, unlimited tokens, 128 tool calls, 200 context messages, single-attempt retry policy. |
| `DefaultRetryPolicy()` / `RetryDelayMs(policy, attempt)` | Default single-attempt retry policy; capped exponential backoff helper (`min(BaseDelayMs * 2^(attempt-1), MaxDelayMs)`). |
| `NewToolSpec(name, description, parametersJson)` | Describe a tool with a JSON Schema object text. |
| `BuildSchemas(specs)` | Validate specs and render the bounded `tools` array; returns `Schemas { Ok, Code, Json }`. |
| `NewSession(id)` | Create a session with JSON array `Messages` and JSON object `State`. |
| `session.AddMessage(role, content)` | Append system/developer/user/assistant text; role and non-empty content validated. |
| `session.AddAssistantCalls(content, toolCalls)` | Append an assistant message carrying tool calls. |
| `session.AddToolResult(callId, content)` | Append a tool message linked to a call id. |
| `SetState` / `GetState` | Store/read a bounded JSON value by literal key (`GetState` returns JSON text or `""`). |
| `SaveSession` / `LoadSession` / `CloneSession` | Versioned JSON round-trip of a session; loading re-validates messages through `ai.BuildChat`; clone deep-copies through the validated JSON form. |
| `Run` / `RunStream` | Append a non-empty user message, then run the bounded loop (`RunStream` forwards text deltas to a `TextSink`). |
| `Loop` / `LoopStream` | Run the bounded loop on the existing session without adding a user message. |
| `RunGuarded` / `LoopGuarded` / `RunStreamGuarded` / `LoopStreamGuarded` | Same as above with a `Policy` that can veto model requests or tool calls. |
| `RunSequential(agents, model, tools, session, input, config)` | Run 1–32 agents in order on one shared session; each stage receives the previous stage's final text as its user message. |
| `NewParallelTask(agent, input, sessionId)` | Create a batch task; an empty `sessionId` defaults to `agent-<index>`. |
| `DefaultParallelConfig()` | Batch limit 128 (1–1,000,000); blocking `MaxWorkers` 8 (1–64), wave timeout 60s, outcome 1MiB, retained 16MiB; keep events. |
| `RunSerialBatch(tasks, model, tools, config, parallel)` / `RunSerialBatchGuarded(..., policy)` | Explicitly serial batch using the same stateful adapters, fresh session per task. |
| `RunParallelBlocking(tasks, launcher, config, parallel)` | Actual bounded blocking-worker waves using independent worker-owned adapters, copied indexed results in input order. |
| `NewOperationLedger(...)` | Coordinator-local bounded admission, exact terminal leases and ordered publication; the caller owns tasks and transport. |
| `RunCoroutineTaskGroup(...)` | WBC-only checked coroutine task coordinator, lazy input and input-ordered sink with bounded refill and cancel/timeout. |
| `ExecuteBlockingParallelJob(request, model, tools, policy)` | Execute one validated copied job inside a worker and return its capped indexed result JSON. |
| `NewStreamAssembler(...)` / `DefaultStreamAssembler()` | Bounded SSE stream assembler state (event/total/event-count/call limits). |
| `FeedAssembler(state, chunk, sink)` / `FinishAssembler(state)` | Feed raw SSE bytes (forwards validated content deltas to `sink`), then finalize into `StreamResult { Ok, Code, Response }`. |
| `EventJson(event)` / `ResultJson(result)` | Render telemetry JSON for one event or an entire run result. |

Interfaces to implement:

- `Model.Generate(bodyJson, sink) -> ai.ChatResponse` — `bodyJson` is a ready
  Chat Completions request body built by `ai.BuildChat`; return a validated
  `ai.ChatResponse`. Non-streaming adapters ignore `sink`.
- `Toolset.Schemas() -> string` — a Chat Completions `tools` JSON array, usually
  `BuildSchemas(...).Json`. Called once per run.
- `Toolset.Call(name, argumentsJson) -> ToolResult` — executed only after the
  runner has checked that the arguments are a bounded JSON object, that the name
  is present in `Schemas()`, that the arguments satisfy the declared parameter
  schema and that the policy allows the call.
- `TextSink.OnDelta(text)` — receives model text deltas when your adapter
  streams; ADK provides `NoSink` for non-streaming runs.
- `Policy.CheckModel(bodyJson) -> PolicyDecision` and
  `Policy.CheckTool(name, argumentsJson) -> PolicyDecision` — return
  `{ Allow: true/false, Code }`. A denied model request aborts the run with the
  policy code (or `ModelDenied`); a denied tool call becomes the model-visible
  tool message `"Error: <code or ToolDenied>"` and the loop continues.
- `HttpTransport.Post(url, headers, body) -> HttpReply` — the only I/O surface
  used by `OpenAiClient`; implement it over your trusted HTTPS stack.

Adapter `OpenAiClient implements Model` fields: `Transport`, `Url`, `ApiKey`
(optional; empty sends no `Authorization` header), `MaxResponseBytes`
(1–1048576). Pass an owned transport value at construction, e.g.
`new OpenAiClient { Transport: new MyTransport {}, ... }`. Error codes:
`InvalidApiKey` (CR/LF/control chars or > 4096 bytes), `InvalidEndpointUrl`,
`InvalidMaxResponseBytes`, transport `Code` or `TransportError`, `RateLimit`
(HTTP 429), `ServerError` (≥ 500), `HttpError` (other non-2xx),
`ResponseTooLarge`, or the `ai.ParseChatResponse` failure code.

Result classes:

- `RunResult { Ok, Code, Text, FinishReason, Steps, ModelAttempts, UsageComplete, UsageOverflow, Events, PromptTokens, CompletionTokens, TotalTokens, DurationMs }`
  — `Steps` counts logical model requests (retries do not add steps); token
  counters sum all attempts of the run; `DurationMs` is wall-clock duration.
- `Event { Kind, Step, Name, CallId, Ok, Content, Code }` — `Kind` is `"model"`
  (response carrying tool calls), `"tool"` (one executed or rejected call),
  `"retry"` (a failed attempt being retried, `Code` is the failure code),
  `"final"` (accepted final answer) or `"error"`.
- `ToolResult { Ok, Content, Error }` — failures become the tool message
  `"Error: <code>"` so the model can recover; they do not abort the run.
- `Session { Id, Messages, State }` — the instruction is prepended as a system
  message on every request and is never written into `Messages`.
- `StreamAssembler { Decoder, Tools, Content, Usage, Valid, Error }` — feed
  state; one-shot (further `Feed`/`Finish` after a terminal `Finish` fail).
  `Finish` maps `ai.CompletedToolCall` entries into OpenAI `tool_calls` JSON.
- `ParallelTask { Agent, Input, SessionId }`, `ParallelConfig { MaxAgents, MaxWorkers, WaveTimeoutMs, MaxOutcomeBytes, MaxRetainedBytes, StopOnError, KeepEvents }`,
  `AgentOutcome { Index, SessionId, Ok, Code, Text, FinishReason, Steps, ModelAttempts, AttemptsComplete, UsageComplete, UsageOverflow, PromptTokens, CompletionTokens, TotalTokens, DurationMs, Events }`,
  `ParallelResult { Ok, Code, Total, Succeeded, Failed, Skipped, Steps, ModelAttempts, AttemptsComplete, UsageComplete, UsageOverflow, PromptTokens, CompletionTokens, TotalTokens, DurationMs, Outcomes }`.

## Contracts and limits

- Request/response framing, role and tool-call linkage, and JSON bounds are
  enforced by `wang-ai`. This kit adds loop bounds: `MaxSteps` 1–64,
  `MaxCompletionTokens` 1–1048576, request/response budgets up to 1 MiB,
  argument budget up to 256 KiB, tool output up to 1 MiB.
- `RunConfig` budgets: `MaxTotalTokens` (0 = unlimited; exceeding returns
  `TokenBudgetExceeded`, the assistant reply is not stored and `Text` keeps the
  last accepted text), `MaxToolCalls` 1–1024 (counts actual tool handler
  invocations; excess calls in the same response get
  `"Error: ToolCallBudgetExceeded"` tool messages so the session stays valid,
  then the run fails with `ToolCallBudgetExceeded`), `MaxContextMessages` 1–255
  (at most that many session messages are sent per request; the oldest whole
  user turns are trimmed from the request only — the session is never
  shortened — and the system instruction is additional).
- `RetryPolicy { MaxAttempts 1–8, BaseDelayMs 0–60000, MaxDelayMs 0–60000 (≥ Base), RetryMode "none"|"transient"|"list"|"all"|"", RetryCodes CSV }`.
  Default: 1 attempt, base 250 ms, max 4000 ms, mode `"transient"`. Transient
  codes: `TransportError`, `TransportDown`, `Timeout`, `RateLimit`,
  `ServerError`, `ProviderError`, `Overloaded`. Retries apply only when
  `Model.Generate` returns `Ok: false` with a matching code; each retry records
  a `"retry"` event and sleeps `RetryDelayMs(policy, attempt)`.
- Parameter schema validation (after `ai.ValidateToolArguments`, before the
  policy and the handler) supports the JSON Schema subset: `type` (string or
  array of types; `boolean`/`integer`/`number`/`string`/`object`/`array`/`null`),
  `nullable: true`, `enum`, `required`, `properties`,
  `additionalProperties: false`, `items`, `minItems`, `maxItems`, `minLength` /
  `maxLength` (Unicode scalar count), `minimum` / `maximum` (numeric), and
  boolean schemas; nesting is capped at depth 32 and unsupported keywords are
  ignored. Violations become `"Error: SchemaValidationFailed"` tool messages
  with event code `SchemaValidationFailed`; the handler is not invoked and the
  loop continues.
- Dispatch order for each tool call: bounded JSON object → declared name →
  schema validation → `Policy.CheckTool` → tool-call budget → `Toolset.Call`.
- Tool names use `[A-Za-z0-9_-]{1,64}`, must be unique, at most 64 tools, and
  each `parameters` text must parse to a JSON object (≤ 64 KiB). Descriptions
  are optional and bounded to 4 KiB.
- Only tools declared in `Schemas()` are dispatched. Calls with invalid
  arguments (`InvalidToolArguments`), undeclared names (`UnknownTool`), schema
  violations (`SchemaValidationFailed`), policy denials, failed handlers
  (`Error`) or oversized output (`ToolOutputTooLarge`) are reported to the
  model as error tool messages and traced as failed tool events.
- `finish_reason == "tool_calls"` appends the assistant tool-call message, runs
  every call in order (≤ 64 per response) and loops. `"stop"` returns the text.
  `"length"` and `"content_filter"` return `Code` `LengthLimit` /
  `ContentFiltered` with any partial text stored in the session.
- Exceeding the model-step budget returns `MaxStepsExceeded` with the last
  assistant text. A failed `Model.Generate` returns its `Code` after retries are
  exhausted. All failures include the events recorded so far.
- Sessions should be persisted at turn boundaries (`SaveSession`/`LoadSession`
  reject unresolved tool-call ids). `SaveSession` emits `"version": 1`; unknown
  versions fail with `UnsupportedSessionVersion`. Loading validates bounded
  JSON, an object root, string `id`, array `messages`, object `state` and
  complete tool linkage.
- `RunSequential` validates the workflow (`EmptyWorkflow`, `TooManyAgents`,
  `EmptyUserMessage`, config codes), aggregates steps/tokens/events with step
  offsets, keeps the last successful stage text, and stops at the first failing
  stage with that stage's `Code`. Stages run unguarded (`Run`).
- `RunStream` and friends only forward model-adapter deltas; streaming assembly
  is done by `StreamAssembler`/`FeedAssembler`/`FinishAssembler` inside a
  `Model` adapter (the runner always builds non-streaming request bodies).
- Registered tools are implicitly authorized unless a `Policy` denies them. Do
  not register a tool unless the caller may execute the action the model
  requests; authorization, credentials and side-effect policy stay in the
  `Toolset`/`Model`/`Policy` implementation.
- `RunSerialBatch` and `RunSerialBatchGuarded` retain ordered, sequential
  behavior with shared mutable adapters. The formerly misleading serial
  `RunParallel` / `RunParallelGuarded` names are intentionally removed;
  migrate existing stateful callers to these explicitly serial names.
- `RunParallelBlocking` is actual bounded concurrent work for **synchronous**
  models/tools. A trusted coordinator-local `BlockingParallelLauncher`
  implements `Launch(token, copiedRequest, reply: Channel<string>) -> Task`.
  It must launch exactly one named scoped worker and return that handle; the
  worker constructs its own Model/Toolset/Policy (and `ExecuteBlockingParallelJob`
  creates a fresh Session), then sends exactly one returned string. The
  coordinator never captures the launcher or arbitrary interfaces in another
  task. The launcher is trusted application code, not a sandbox.
- `MaxAgents` 1–1,000,000 bounds input batch count, **not parallelism**;
  `MaxWorkers` 1–64 bounds active admitted jobs, default8. Each wave admits
  at most this many tasks, then joins/drains every admitted task. `StopOnError`
  stops future waves after observed failure, not already admitted jobs. The
  cancellation token is shared within the wave, default 60s (1–60,000ms),
  cooperative only; custom blocking code must honor cancellation and bound its
  own I/O. No automatic batch replay, though existing explicitly configured
  model retry policy remains in effect. Missing, malformed, wrong-index,
  oversized and cancelled outcomes are explicit failures; indices and result
  order are stable. An empty batch is a successful no-op.
- Accounting is independent of retained result content. `Steps` is logical model
  steps; `ModelAttempts` is actual `Model.Generate` invocations including
  explicitly configured retry calls, NOT an HTTP wire-request or billing count.
  `UsageComplete` means each attempted response supplied all three valid usage
  fields; absent/malformed usage contributes only known fields and marks
  incomplete. `AttemptsComplete:false` means a dispatched worker failed to
  report exact attempts (missing/malformed/cancelled); reported counters are
  known subtotals, never assumed zero spend. `UsageOverflow:true` preserves the
  representable known subtotal without wrap/saturation and stops admission.
  Oversized/retention-discarded content still carries its validated accounting
  in the v2 copied response; version1 worker envelopes are refused. The existing
  `MaxTotalTokens` threshold is checked after a provider response, not a
  pre-admission spend cap.
- Copied request ≤1MiB, session id ≤128 UTF-8 bytes, result 1KiB–1MiB, retained
  logical budget 1KiB–64MiB (default16MiB), includes minimum logical row charge
  1KiB plus conservatively estimated escaped content. The actual memory heap
  is not this byte count. An exhausted retained budget stops admission; completed
  results whose payload cannot be kept are explicit `OutcomeBudgetExceeded`
  failures, not retried. `KeepEvents:false` omits per-job event contents.
- The blocking task adapter may use OS worker threads. It is **not** an
  async/coroutine scheduler or provider throughput promise. `RunParallel`
  is reserved for genuine coroutine-first nonblocking execution; not available
  in this release. See [the reproducible blocking-worker receipt](docs/ParallelBlocking.md).
- Telemetry helpers (`EventJson`/`ResultJson`) include message content; redact
  before shipping to untrusted sinks. The library itself logs nothing.
- Not included: provider-specific options, Responses API, parallel tool
  execution, tokenizers/cost estimation, async/concurrent schedulers, true
  multi-threaded execution of injected `Model`/`Toolset` handlers.

## Local verification

```sh
wang check .
wang format --check .
wang test tests/Adk.test.wang --strict -j 1
wang test tests/Adk.test.wang --strict --native -j 1
wang test tests/Session.test.wang --strict -j 1
wang test tests/Session.test.wang --strict --native -j 1
wang test tests/Streaming.test.wang --strict -j 1
wang test tests/Streaming.test.wang --strict --native -j 1
wang test tests/Resilience.test.wang --strict -j 1
wang test tests/Resilience.test.wang --strict --native -j 1
wang test tests/Parallel.test.wang --strict -j 1
wang test tests/Parallel.test.wang --strict --native -j 1
wang test tests/ActualParallel.test.wang --strict -j 1
wang test tests/ActualParallel.test.wang --wbc --strict -j 1
CWANG=0 wang test tests/ActualParallel.test.wang --native --strict -j 1
```

The exact v3 lock uses the existing AI commit; acquire it explicitly with
`wang get . --install ai --commit 8f399788638d2e9a82cd90e50114d86f3473a4e4 --reachable`.
For the offline demo or API generator, use an owned private copy and temporarily
set its declared package entry to `examples/OfflineDemo.wang` or
`tools/GenerateApi.wang`, then run `wang run .`; the current typed v3 loader
refuses nested standalone source entrypoints. Restore the manifest.

All tests use offline synthetic fixtures (scripted models, in-memory toolsets
and a fake HTTP transport). No real provider, TLS, network I/O or paid call is
performed. Historical Windows amd64 Wang 1.0.10 receipt before this batch: 53 VM and 53 native tests passed. New blocking-worker scope is verified separately on [the exact current compiler and Mac arm64](docs/ParallelBlocking.md); no current Windows execution claim.

MIT license.
[WBC coroutine task group](docs/CoroutineTaskGroup.md): ADK 0.1.5 on Wang 1.1.0; actual WBC 3/3 mock asynchronous refill before first pending timer, timeout and terminal cancellation, missing-payload and sink/source bounds. No full model RunParallel or source/native fallback.

[Bounded operation coordinator](docs/OperationLedger.md): ADK 0.1.4 on Wang 1.1.0, fixed resident credits and ordered publication, exact terminal leases and cancel/drain. Actual affected pure ledger VM/WBC/native 4/4 each; separate actual WBC completion-owner refill/cancel 1/1. No full RunParallel or provider-throughput claim.

[Scoped WBC coroutine transport probes](integration/coroutine-probes/README.md) independently verify real ready-driven refill, parked retry/cancel/no replay and held split binary frames; they do not expose an ADK coroutine-first API yet.

[Installed coroutine one-turn composition / 已安装单轮协程组合](integration/coroutine-probes/installed-consumer/README.md): actual strict WBC 8/32 concurrent in-flight, continuous refill and canonical HTTP/AI/session parsing; not full coroutine-first ADK API, TLS or production.

[Completion-owner coroutine integration / 终态完成队列实测](integration/coroutine-probes/completion-owner/README.md): six actual strict WBC modes including 8/32 continuous refill, worker panic without payload and StopOnError cancel/drain; scoped fixture only.

Custom `Model` replies are validated by the same typed response contract as `wang-ai` raw parsing (exact AI pin ac668ff). A successful final reply must append a nonempty assistant message; malformed calls or failed session append stop before tools/next model call, and known usage/attempts remain counted without automatic blank-code retry. Empty length/content-filter retains explicit incomplete outcome without fake success. This is a synchronous adapter contract fix, not coroutine support.

Current canonical source: `Adk` and exact `Ai` (`fb8a4df16ddcca99aa6eb3693f990cc36e5df5e9`), current primary compiler `1975465df82c`, CWANG=0 strict ownership and 61/61 synthetic source VM tests; no provider fees or calls. `RunParallelBlocking` remains explicitly blocking workers; coroutine-first full ADK execution is not claimed.
