# adk-wang

[English](README.md) | 简体中文 | [生成的 API 文档](docs/API.html)

基于 [wang-ai](https://github.com/neko233-com/wang-ai) 的 Wang 语言有界 Agent
Development Kit（ADK）：把 Chat Completions 协议串成可运行的工具调用循环，提供
Agent、工具声明、会话历史/状态与事件轨迹。不做网络 I/O、不保存密钥、不写日志，
由调用方注入 `Model` 与 `Toolset`。

## 依赖

```toml
[dependencies]
ai = { git = "https://github.com/neko233-com/wang-ai", branch = "main" }
adk = { git = "https://github.com/neko233-com/adk-wang", branch = "main" }
```

消费方包内用 `import adk;` 导入；本仓库自身测试与示例用
`import "../src/Lib.wang" as Adk;`。发布版本请保留勾选的 `wang.lock`。

## 快速开始

完整可运行脚本见 [`examples/OfflineDemo.wang`](examples/OfflineDemo.wang)。

```wang
// 在你信任的 HTTPS 传输之上实现一个 Model。
class OpenAiModel implements adk.Model {
    // 具体的传输、端点与鉴权字段。
    fn Generate(bodyJson: string, sink: adk.TextSink) -> ai.ChatResponse {
        // 将 bodyJson POST 到 Chat Completions 端点，再用
        // ai.ParseChatResponse(body, 1048576) 校验响应体；或使用
        // ai.NewToolAssembler 组装流式工具调用并返回已校验的 ai.ChatResponse。
    }
}

// 实现一个 Toolset：声明 schema，按工具名分发。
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

## 公开 API

| 成员 | 用途 |
| --- | --- |
| `NewAgent(name, model, instruction)` | 创建智能体；`MaxSteps` 为 0 时沿用 `RunConfig.MaxSteps`。 |
| `DefaultConfig()` | 8 次模型调用、1024 输出令牌、512 KiB 请求、1 MiB 响应、64 KiB 参数、64 KiB 工具输出。 |
| `NewToolSpec(name, description, parametersJson)` | 用 JSON Schema 对象文本描述工具。 |
| `BuildSchemas(specs)` | 校验工具声明并生成有界的 `tools` 数组，返回 `Schemas { Ok, Code, Json }`。 |
| `NewSession(id)` | 创建会话，含 JSON 数组 `Messages` 与 JSON 对象 `State`。 |
| `session.AddMessage(role, content)` | 追加 system/developer/user/assistant 文本消息，校验角色与非空内容。 |
| `session.AddAssistantCalls(content, toolCalls)` | 追加携带工具调用的 assistant 消息。 |
| `session.AddToolResult(callId, content)` | 追加关联调用 id 的 tool 消息。 |
| `SetState` / `GetState` | 按字面量键存/取有界 JSON 值（`GetState` 返回 JSON 文本或 `""`）。 |
| `SaveSession` / `LoadSession` | 会话 JSON 往返；加载时经 `ai.BuildChat` 重新校验消息。 |
| `Run` / `RunStream` | 追加非空用户消息后运行有界循环（`RunStream` 把文本增量转发给 `TextSink`）。 |
| `Loop` / `LoopStream` | 在已有会话上运行有界循环，不追加用户消息。 |

需要实现的接口：

- `Model.Generate(bodyJson, sink) -> ai.ChatResponse` — `bodyJson` 是
  `ai.BuildChat` 生成的完整 Chat Completions 请求体；返回已校验的
  `ai.ChatResponse`。非流式适配器忽略 `sink`。
- `Toolset.Schemas() -> string` — Chat Completions `tools` JSON 数组，通常取
  `BuildSchemas(...).Json`，每次运行调用一次。
- `Toolset.Call(name, argumentsJson) -> ToolResult` — 仅在运行器确认参数是有界
  JSON 对象、且名称出现在 `Schemas()` 中后才调用。
- `TextSink.OnDelta(text)` — 适配器流式输出时接收文本增量；非流式运行由 ADK
  传入 `NoSink`。

结果类：

- `RunResult { Ok, Code, Text, Steps, Events, PromptTokens, CompletionTokens, TotalTokens }`
  — `Steps` 为模型调用次数；令牌计数累计本次运行所有步骤。
- `Event { Kind, Step, Name, CallId, Ok, Content, Code }` — `Kind` 取 `"model"`
  （带工具调用的响应）、`"tool"`（一次执行或被拒的调用，`Name` 为工具名，
  `CallId` 与 `Content` 为模型可见结果）、`"final"`（被接受的最终回答）或
  `"error"`。
- `ToolResult { Ok, Content, Error }` — 工具失败会变成 `"Error: <code>"` 工具消息
  让模型自行恢复，不中断运行。
- `Session { Id, Messages, State }` — instruction 每次请求作为 system 消息前置，
  不会写入 `Messages`。

## 契约与上限

- 请求/响应帧、角色与工具调用关联、JSON 边界由 `wang-ai` 校验。本套件负责循环
  上限：`MaxSteps` 1–64、`MaxCompletionTokens` 1–1048576、请求/响应预算最高
  1 MiB、参数预算最高 256 KiB、工具输出最高 1 MiB。
- 工具名需满足 `[A-Za-z0-9_-]{1,64}` 且唯一，最多 64 个；`parameters` 文本必须
  解析为 JSON 对象（≤ 64 KiB）；描述可省略，上限 4 KiB。
- 只分发在 `Schemas()` 中声明的工具。参数非法（`InvalidToolArguments`）、名称
  未声明（`UnknownTool`）、处理器失败（`Error`）或输出超限
  （`ToolOutputTooLarge`）都会作为错误工具消息回传给模型，并记录失败工具事件。
- `finish_reason == "tool_calls"` 时追加 assistant 工具调用消息，按顺序执行全部
  调用（每次响应 ≤ 64 个）后继续循环；`"stop"` 直接返回文本；`"length"` 与
  `"content_filter"` 返回 `Code` `LengthLimit` / `ContentFiltered`，部分文本
  已写入会话。
- 超过模型调用预算返回 `MaxStepsExceeded` 与最后一段助手文本；`Model.Generate`
  失败则原样返回其 `Code`。所有失败结果都包含已记录的事件。
- 会话应在回合边界持久化（`SaveSession`/`LoadSession` 会拒绝未配对的工具调用
  id）。加载时校验有界 JSON、对象根、字符串 `id`、数组 `messages`、对象
  `state` 以及完整的工具调用关联。
- 已注册工具视为已授权。只有调用方允许执行模型所请求的动作时才可注册；鉴权、
  凭据与副作用策略仍由 `Toolset`/`Model` 实现负责。
- 不包含：供应商特有选项、Responses API、重试、并行工具执行、多智能体编排、
  分词器/费用估算。

## 本地验证

```sh
wang check .
wang test tests/Adk.test.wang --strict -j 1
wang test tests/Adk.test.wang --strict --native -j 1
wang test tests/Session.test.wang --strict -j 1
wang test tests/Session.test.wang --strict --native -j 1
wang run examples/OfflineDemo.wang
wang run tools/GenerateApi.wang
```

全部测试使用离线合成夹具（脚本化模型、内存工具集）。不访问真实供应商、TLS、
网络或付费调用。Windows amd64 + Wang 1.0.10 实测：VM 18 个、native 18 个测试
全部通过，0 个 unsupported。

MIT 协议。