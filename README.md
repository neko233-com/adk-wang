# adk-wang

English | [简体中文](README-CN.md) | [Generated API](docs/API.html)

A small, bounded Agent Development Kit (ADK) in Wang, layered on
[wang-ai](https://github.com/neko233-com/wang-ai). It wires the Chat
Completions protocol into a runnable tool-calling loop with agents, tool
declarations, session history/state and event traces. It performs no network
I/O, stores no API keys and logs nothing: callers inject a `Model` and a
`Toolset`.

## Dependency

```toml
[dependencies]
ai = { git = "https://github.com/neko233-com/wang-ai", branch = "main" }
adk = { git = "https://github.com/neko233-com/adk-wang", branch = "main" }
```

Import with `import adk;` inside a consumer package (this repository uses
`import "../src/Lib.wang" as Adk;` in its own tests and examples). Keep the
checked-in `wang.lock` pinned when you install a release.

## Quick start

See [`examples/OfflineDemo.wang`](examples/OfflineDemo.wang) for a complete,
runnable scripted example.

```wang
// Implement one Model over your trusted HTTPS transport.
class OpenAiModel implements adk.Model {
    // Your concrete transport, endpoint and authorization fields.
    fn Generate(bodyJson: string, sink: adk.TextSink) -> ai.ChatResponse {
        // POST bodyJson to a Chat Completions endpoint, then validate the body
        // with ai.ParseChatResponse(body, 1048576) (or assemble SSE tool calls
        // with ai.NewToolAssembler and return a validated ai.ChatResponse).
    }
}

// Implement one Toolset: declare schemas and dispatch by tool name.
class Tools implements adk.Toolset {
    fn Schemas() -> string {
        const specs: List<adk.ToolSpec> = List.New();
        specs.Push(adk.NewToolSpec("add", "Add two integers", r#"{"type":"object","properties":{"a":{"type":"integer"},"b":{"type":"integer"}}}"#));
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
    const session = adk.NewSession("chat-1");
    const result = adk.Run(agent, new OpenAiModel {}, new Tools {}, session, "What is 2 + 3?", adk.DefaultConfig());
    Assert(result.Ok);
    Io.Println(result.Text);
}
```

## Public API

| Item | Purpose |
| --- | --- |
| `NewAgent(name, model, instruction)` | Create an agent; `MaxSteps` 0 defers to `RunConfig.MaxSteps`. |
| `DefaultConfig()` | 8 model calls, 1024 completion tokens, 512 KiB request, 1 MiB response, 64 KiB arguments, 64 KiB tool output. |
| `NewToolSpec(name, description, parametersJson)` | Describe a tool with a JSON Schema object text. |
| `BuildSchemas(specs)` | Validate specs and render the bounded `tools` array; returns `Schemas { Ok, Code, Json }`. |
| `NewSession(id)` | Create a session with JSON array `Messages` and JSON object `State`. |
| `session.AddMessage(role, content)` | Append system/developer/user/assistant text; role and non-empty content validated. |
| `session.AddAssistantCalls(content, toolCalls)` | Append an assistant message carrying tool calls. |
| `session.AddToolResult(callId, content)` | Append a tool message linked to a call id. |
| `SetState` / `GetState` | Store/read a bounded JSON value by literal key (`GetState` returns JSON text or `""`). |
| `SaveSession` / `LoadSession` | JSON round-trip of a session; loading re-validates messages through `ai.BuildChat`. |
| `Run` / `RunStream` | Append a non-empty user message, then run the bounded loop (`RunStream` forwards text deltas to a `TextSink`). |
| `Loop` / `LoopStream` | Run the bounded loop on the existing session without adding a user message. |

Interfaces to implement:

- `Model.Generate(bodyJson, sink) -> ai.ChatResponse` — `bodyJson` is a ready
  Chat Completions request body built by `ai.BuildChat`; return a validated
  `ai.ChatResponse`. Non-streaming adapters ignore `sink`.
- `Toolset.Schemas() -> string` — a Chat Completions `tools` JSON array, usually
  `BuildSchemas(...).Json`. Called once per run.
- `Toolset.Call(name, argumentsJson) -> ToolResult` — executed only after the
  runner has checked that the arguments are a bounded JSON object and that the
  name is present in `Schemas()`.
- `TextSink.OnDelta(text)` — receives model text deltas when your adapter
  streams; ADK provides `NoSink` for non-streaming runs.

Result classes:

- `RunResult { Ok, Code, Text, Steps, Events, PromptTokens, CompletionTokens, TotalTokens }`
  — `Steps` counts model calls; token counters sum all steps of the run.
- `Event { Kind, Step, Name, CallId, Ok, Content, Code }` — `Kind` is `"model"`
  (response carrying tool calls), `"tool"` (one executed or rejected call,
  `Name` is the tool name, `CallId` and `Content` are the model-visible result),
  `"final"` (accepted final answer) or `"error"`.
- `ToolResult { Ok, Content, Error }` — failures become the tool message
  `"Error: <code>"` so the model can recover; they do not abort the run.
- `Session { Id, Messages, State }` — the instruction is prepended as a system
  message on every request and is never written into `Messages`.

## Contracts and limits

- Request/response framing, role and tool-call linkage, and JSON bounds are
  enforced by `wang-ai`. This kit adds loop bounds: `MaxSteps` 1–64,
  `MaxCompletionTokens` 1–1048576, request/response budgets up to 1 MiB,
  argument budget up to 256 KiB, tool output up to 1 MiB.
- Tool names use `[A-Za-z0-9_-]{1,64}`, must be unique, at most 64 tools, and
  each `parameters` text must parse to a JSON object (≤ 64 KiB). Descriptions
  are optional and bounded to 4 KiB.
- Only tools declared in `Schemas()` are dispatched. Calls with invalid
  arguments (`InvalidToolArguments`), undeclared names (`UnknownTool`), failed
  handlers (`Error`) or oversized output (`ToolOutputTooLarge`) are reported to
  the model as error tool messages and traced as failed tool events.
- `finish_reason == "tool_calls"` appends the assistant tool-call message, runs
  every call in order (≤ 64 per response) and loops. `"stop"` returns the text.
  `"length"` and `"content_filter"` return `Code` `LengthLimit` /
  `ContentFiltered` with any partial text stored in the session.
- Exceeding the model-call budget returns `MaxStepsExceeded` with the last
  assistant text. A failed `Model.Generate` returns its `Code`. All failures
  include the events recorded so far.
- Sessions should be persisted at turn boundaries (`SaveSession`/`LoadSession`
  reject unresolved tool-call ids). Loading validates bounded JSON, an object
  root, string `id`, array `messages`, object `state` and complete tool linkage.
- Registered tools are implicitly authorized. Do not register a tool unless the
  caller may execute the action the model requests; authorization, credentials
  and side-effect policy stay in the `Toolset`/`Model` implementation.
- Not included: provider-specific options, Responses API, retries, parallel
  tool execution, multi-agent composition, tokenizers/cost estimation.

## Local verification

```sh
wang check .
wang test tests/Adk.test.wang --strict -j 1
wang test tests/Adk.test.wang --strict --native -j 1
wang test tests/Session.test.wang --strict -j 1
wang test tests/Session.test.wang --strict --native -j 1
wang run examples/OfflineDemo.wang
wang run tools/GenerateApi.wang
```

All tests use offline synthetic fixtures (scripted models, in-memory toolsets).
No real provider, TLS, network I/O or paid call is performed. Verified on
Windows amd64 with Wang 1.0.10: 18 VM tests and 18 native tests passed, zero
unsupported.

MIT license.
