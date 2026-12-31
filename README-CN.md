# adk-wang

[English](README.md) | 简体中文 | [生成的 API 文档](docs/API.html)

基于 [wang-ai](https://github.com/neko233-com/wang-ai) 的 Wang 语言有界、面向生产的
Agent Development Kit（ADK）：把 Chat Completions 协议串成可运行的工具调用循环，
提供 Agent、工具声明、JSON Schema 参数校验、策略守卫、带指数退避的重试、令牌/工具/
上下文预算、SSE 流式组装、OpenAI 兼容 HTTP 适配器、串行多智能体编排与有界操作协调。

核心库不做网络 I/O、不保存密钥、不写日志：由调用方注入 `Model`、`Toolset`、
`TextSink` 与（可选）`Policy`。唯一带网络能力的部分是 `OpenAiClient` 适配器，且它只
调用调用方提供的 `HttpTransport`。

## 依赖

```toml
[dependencies]
Ai = { git = "https://github.com/neko233-com/wang-ai", branch = "main" }
Adk = { git = "https://github.com/neko233-com/adk-wang", branch = "main" }
```

消费方包内用 `import Adk;` 导入；本仓库自身测试与示例用
`import "../src/Lib.wang" as Adk;`。发布版本请保留勾选的 `wang.lock`。

## 快速开始

完整可运行脚本见 [`examples/OfflineDemo.wang`](examples/OfflineDemo.wang)。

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
    config.Retry.MaxAttempts = 3; // 默认只重试瞬态错误
    const session = adk.NewSession("chat-1");
    // model 实现 adk.Model（OpenAiClient 是现成适配器）
    const result = adk.Run(agent, new OpenAiModel {}, new Tools {}, session, "What is 2 + 3?", config);
    Assert(result.Ok);
    Io.Println(result.Text);
}
```

接入 OpenAI 兼容适配器与 SSE 组装器：

```wang
// transport 实现 adk.HttpTransport.Post(url, headers, body) -> HttpReply
const client = new adk.OpenAiClient {
    Transport: new MyTransport {},
    Url: "https://api.example.com/v1/chat/completions",
    ApiKey: apiKey,
    MaxResponseBytes: 1048576,
};

// SSE 流：逐块喂给组装器，最后 Finish。
const assembler = adk.DefaultStreamAssembler();
Assert(adk.FeedAssembler(assembler, chunkBytes, sink));
const assembled = adk.FinishAssembler(assembler);
if (assembled.Ok) { return assembled.Response; }
```

## 公开 API

| 成员 | 用途 |
| --- | --- |
| `NewAgent(name, model, instruction)` | 创建智能体；`MaxSteps` 为 0 时沿用 `RunConfig.MaxSteps`。 |
| `DefaultConfig()` | 8 次模型步、1024 输出令牌、512 KiB 请求、1 MiB 响应、64 KiB 参数、64 KiB 工具输出、令牌不限、128 次工具调用、200 条上下文消息、单次尝试重试策略。 |
| `DefaultRetryPolicy()` / `RetryDelayMs(policy, attempt)` | 默认单次尝试重试策略；有上限指数退避辅助函数（`min(BaseDelayMs * 2^(attempt-1), MaxDelayMs)`）。 |
| `NewToolSpec(name, description, parametersJson)` | 用 JSON Schema 对象文本描述工具。 |
| `BuildSchemas(specs)` | 校验工具声明并生成有界的 `tools` 数组，返回 `Schemas { Ok, Code, Json }`。 |
| `NewSession(id)` | 创建会话，含 JSON 数组 `Messages` 与 JSON 对象 `State`。 |
| `session.AddMessage(role, content)` | 追加 system/developer/user/assistant 文本消息，校验角色与非空内容。 |
| `session.AddAssistantCalls(content, toolCalls)` | 追加携带工具调用的 assistant 消息。 |
| `session.AddToolResult(callId, content)` | 追加关联调用 id 的 tool 消息。 |
| `SetState` / `GetState` | 按字面量键存/取有界 JSON 值（`GetState` 返回 JSON 文本或 `""`）。 |
| `SaveSession` / `LoadSession` / `CloneSession` | 带版本号的会话 JSON 往返；加载时经 `ai.BuildChat` 重新校验消息；克隆走已校验 JSON 深拷贝。 |
| `Run` / `RunStream` | 追加非空用户消息后运行有界循环（`RunStream` 把文本增量转发给 `TextSink`）。 |
| `Loop` / `LoopStream` | 在已有会话上运行有界循环，不追加用户消息。 |
| `RunGuarded` / `LoopGuarded` / `RunStreamGuarded` / `LoopStreamGuarded` | 同上，但带 `Policy` 可否决模型请求或工具调用。 |
| `RunSequential(agents, model, tools, session, input, config)` | 在共享会话上顺序运行 1–32 个智能体，每阶段把上一阶段最终文本作为用户消息输入。 |
| `NewParallelTask(agent, input, sessionId)` | 创建批次任务；空 `sessionId` 默认为 `agent-<index>`。 |
| `DefaultParallelConfig()` | 批次默认128（1–1,000,000）、阻塞 worker 默认8（1–64）、每波60秒，有界结果与聚合预算。 |
| `RunSerialBatch(tasks, model, tools, config, parallel)` / `RunSerialBatchGuarded(..., policy)` | 明确顺序执行，共用有状态适配器、每任务独立会话。 |
| `RunParallelBlocking(tasks, launcher, config, parallel)` | 实际并行的有界阻塞 worker 批次，每 worker 拥有独立适配器，按输入顺序收集结果。 |
| `NewOperationLedger(...)` | 协调线程本地有界接纳、精确终态租约和按输入顺序发布；任务、传输由调用方负责。 |
| `RunCoroutineTaskGroup(...)` | WBC 专用受检真协程任务协调器，按需输入、有序 sink、有界补位与取消/超时。 |
| `ExecuteBlockingParallelJob(request, model, tools, policy)` | 在 worker 内执行复制请求，返回有界带索引 JSON。 |
| `NewStreamAssembler(...)` / `DefaultStreamAssembler()` | 有界 SSE 流组装器状态（单事件/总量/事件数/调用数上限）。 |
| `FeedAssembler(state, chunk, sink)` / `FinishAssembler(state)` | 输入原始 SSE 字节（把已校验文本增量转发给 `sink`），随后收尾为 `StreamResult { Ok, Code, Response }`。 |
| `EventJson(event)` / `ResultJson(result)` | 把单个事件或整个运行结果渲染为遥测 JSON。 |

需要实现的接口：

- `Model.Generate(bodyJson, sink) -> ai.ChatResponse` — `bodyJson` 是
  `ai.BuildChat` 生成的完整 Chat Completions 请求体；返回已校验的
  `ai.ChatResponse`。非流式适配器忽略 `sink`。
- `Toolset.Schemas() -> string` — Chat Completions `tools` JSON 数组，通常取
  `BuildSchemas(...).Json`，每次运行调用一次。
- `Toolset.Call(name, argumentsJson) -> ToolResult` — 仅在运行器确认参数是有界
  JSON 对象、名称出现在 `Schemas()` 中、参数满足声明的 schema 且策略放行后才调用。
- `TextSink.OnDelta(text)` — 适配器流式输出时接收文本增量；非流式运行由 ADK
  传入 `NoSink`。
- `Policy.CheckModel(bodyJson) -> PolicyDecision` 与
  `Policy.CheckTool(name, argumentsJson) -> PolicyDecision` — 返回
  `{ Allow: true/false, Code }`。模型被拒则中止运行并返回策略码（或
  `ModelDenied`）；工具被拒则变成模型可见的 `"Error: <code 或 ToolDenied>"`
  工具消息，循环继续。
- `HttpTransport.Post(url, headers, body) -> HttpReply` — `OpenAiClient` 唯一使用
  的 I/O 面；在调用方信任的 HTTPS 栈上实现。

适配器 `OpenAiClient implements Model` 的字段：`Transport`、`Url`、`ApiKey`
（可空；为空时不发 `Authorization` 头）、`MaxResponseBytes`（1–1048576）。构造时
直接传自有 transport 值，例如 `new OpenAiClient { Transport: new MyTransport {}, ... }`。
错误码：`InvalidApiKey`（含 CR/LF/控制字符或超 4096 字节）、`InvalidEndpointUrl`、
`InvalidMaxResponseBytes`、传输层 `Code` 或 `TransportError`、`RateLimit`（429）、
`ServerError`（≥ 500）、`HttpError`（其他非 2xx）、`ResponseTooLarge`，或
`ai.ParseChatResponse` 的失败码。

结果类：

- `RunResult { Ok, Code, Text, FinishReason, Steps, ModelAttempts, UsageComplete, UsageOverflow, Events, PromptTokens, CompletionTokens, TotalTokens, DurationMs }`
  — `Steps` 统计逻辑模型请求次数（重试不增加步数）；令牌计数累计所有尝试；
  `DurationMs` 为墙钟耗时。
- `Event { Kind, Step, Name, CallId, Ok, Content, Code }` — `Kind` 取 `"model"`
  （带工具调用的响应）、`"tool"`（一次执行或被拒的调用）、`"retry"`（失败尝试
  正在重试，`Code` 为失败码）、`"final"`（被接受的最终回答）或 `"error"`。
- `ToolResult { Ok, Content, Error }` — 工具失败会变成 `"Error: <code>"` 工具消息
  让模型自行恢复，不中断运行。
- `Session { Id, Messages, State }` — instruction 每次请求作为 system 消息前置，
  不会写入 `Messages`。
- `StreamAssembler { Decoder, Tools, Content, Usage, Valid, Error }` — 输入态；
  一次性使用（终态 `Finish` 后再 `Feed`/`Finish` 失败）。`Finish` 把
  `ai.CompletedToolCall` 映射为 OpenAI `tool_calls` JSON。
- `ParallelTask { Agent, Input, SessionId }`、`ParallelConfig { MaxAgents, MaxWorkers, WaveTimeoutMs, MaxOutcomeBytes, MaxRetainedBytes, StopOnError, KeepEvents }`、
  `AgentOutcome { Index, SessionId, Ok, Code, Text, FinishReason, Steps, ModelAttempts, AttemptsComplete, UsageComplete, UsageOverflow, PromptTokens, CompletionTokens, TotalTokens, DurationMs, Events }`、
  `ParallelResult { Ok, Code, Total, Succeeded, Failed, Skipped, Steps, ModelAttempts, AttemptsComplete, UsageComplete, UsageOverflow, PromptTokens, CompletionTokens, TotalTokens, DurationMs, Outcomes }`。

## 契约与上限

- 请求/响应帧、角色与工具调用关联、JSON 边界由 `wang-ai` 校验。本套件负责循环
  上限：`MaxSteps` 1–64、`MaxCompletionTokens` 1–1048576、请求/响应预算最高
  1 MiB、参数预算最高 256 KiB、工具输出最高 1 MiB。
- `RunConfig` 预算：`MaxTotalTokens`（0 = 不限；超限返回 `TokenBudgetExceeded`，
  不写入 assistant 消息，`Text` 保留最后一次被接受的文本）、`MaxToolCalls`
  1–1024（只统计真正调用工具处理器的次数；同一响应中超出者补
  `"Error: ToolCallBudgetExceeded"` 工具消息使会话保持合法，随后运行以
  `ToolCallBudgetExceeded` 失败）、`MaxContextMessages` 1–255（每次请求最多发送
  这么多条会话消息，从请求中裁掉最旧的完整用户轮次，绝不缩短会话本身；system
  instruction 另算）。
- `RetryPolicy { MaxAttempts 1–8, BaseDelayMs 0–60000, MaxDelayMs 0–60000 (≥ Base), RetryMode "none"|"transient"|"list"|"all"|"", RetryCodes CSV }`。
  默认：1 次尝试、基数 250 ms、上限 4000 ms、模式 `"transient"`。瞬态码：
  `TransportError`、`TransportDown`、`Timeout`、`RateLimit`、`ServerError`、
  `ProviderError`、`Overloaded`。仅当 `Model.Generate` 返回 `Ok: false` 且错误码
  命中策略时重试；每次重试记录 `"retry"` 事件并休眠
  `RetryDelayMs(policy, attempt)`。
- 参数 schema 校验（在 `ai.ValidateToolArguments` 之后、策略与处理器之前）支持 JSON
  Schema 子集：`type`（字符串或类型数组；`boolean`/`integer`/`number`/`string`/
  `object`/`array`/`null`）、`nullable: true`、`enum`、`required`、`properties`、
  `additionalProperties: false`、`items`、`minItems`、`maxItems`、`minLength` /
  `maxLength`（Unicode 标量计数）、`minimum` / `maximum`（数值）以及布尔 schema；
  嵌套深度上限 32，不支持的关键字忽略。违规变成 `"Error: SchemaValidationFailed"`
  工具消息与 `SchemaValidationFailed` 事件码；不调用处理器，循环继续。
- 每次工具调用的分发顺序：有界 JSON 对象 → 已声明名称 → schema 校验 →
  `Policy.CheckTool` → 工具调用预算 → `Toolset.Call`。
- 工具名需满足 `[A-Za-z0-9_-]{1,64}` 且唯一，最多 64 个；`parameters` 文本必须
  解析为 JSON 对象（≤ 64 KiB）；描述可省略，上限 4 KiB。
- 只分发在 `Schemas()` 中声明的工具。参数非法（`InvalidToolArguments`）、名称
  未声明（`UnknownTool`）、schema 违规（`SchemaValidationFailed`）、策略拒绝、
  处理器失败（`Error`）或输出超限（`ToolOutputTooLarge`）都会作为错误工具消息
  回传给模型，并记录失败工具事件。
- `finish_reason == "tool_calls"` 时追加 assistant 工具调用消息，按顺序执行全部
  调用（每次响应 ≤ 64 个）后继续循环；`"stop"` 直接返回文本；`"length"` 与
  `"content_filter"` 返回 `Code` `LengthLimit` / `ContentFiltered`，部分文本
  已写入会话。
- 超过模型步数预算返回 `MaxStepsExceeded` 与最后一段助手文本；`Model.Generate`
  失败在重试耗尽后原样返回其 `Code`。所有失败结果都包含已记录的事件。
- 会话应在回合边界持久化（`SaveSession`/`LoadSession` 会拒绝未配对的工具调用
  id）。`SaveSession` 输出 `"version": 1`；未知版本返回
  `UnsupportedSessionVersion`。加载时校验有界 JSON、对象根、字符串 `id`、数组
  `messages`、对象 `state` 以及完整的工具调用关联。
- `RunSequential` 先校验工作流（`EmptyWorkflow`、`TooManyAgents`、
  `EmptyUserMessage`、配置码），聚合步数/令牌/事件（步号偏移），保留最后成功阶段
  文本，并在首个失败阶段以该阶段 `Code` 停止。各阶段以非守卫 `Run` 执行。
- `RunStream` 系列只转发模型适配器的增量；流式组装由 `Model` 适配器内部的
  `StreamAssembler`/`FeedAssembler`/`FinishAssembler` 完成（运行器始终构造非流式
  请求体）。
- 已注册工具视为已授权，除非 `Policy` 拒绝。只有调用方允许执行模型所请求的动作时
  才可注册；鉴权、凭据与副作用策略仍由 `Toolset`/`Model`/`Policy` 实现负责。
- 旧 `RunParallel` / `RunParallelGuarded` 实际为串行，现改名
  `RunSerialBatch` / `RunSerialBatchGuarded`，保留共用有状态模型、工具与策略的
  调用顺序，不再误称并行。
- `RunParallelBlocking` 是同步模型/工具的真实有界阻塞并行。调用方在协调线程
  提供可信 `BlockingParallelLauncher`，其 `Launch(token, request, reply)`
  必须只启动一个具名 scoped task 并返回 Task；worker 内创建独立 Model/Toolset/Policy，
  调用 `ExecuteBlockingParallelJob` 创建新会话、执行复制请求，并发送恰好一个
  带索引的响应。Launcher 不跨任务，任意实现并非安全沙箱。
- `MaxAgents` 1–1,000,000 是任务数上限而非并发数；`MaxWorkers` 1–64
  默认8。按波次启动、等待和回收；`StopOnError` 在发现失败后停止下一波，已启动
  任务完成或协作取消。每波默认60秒（1–60000毫秒），自定义同步 I/O 必须自行
  限时并遵守取消。禁止批次自动重放；原有显式模型重试策略另行生效。结果按输入
  顺序排列，缺失/错索引/非法/超限/取消均显式失败。
- 计数与保留结果正文独立：`Steps` 是逻辑模型步骤，`ModelAttempts`
  是实际 `Model.Generate` 调用次数（含显式重试），不是 HTTP 请求次数或费用。
  `UsageComplete` 表示所有已尝试响应都含合法三项用量；缺失/非法只累加已知字段，
  标记不完整。worker 已派发却缺失/非法/取消返回时 `AttemptsComplete:false`，
  不是零费用。聚合溢出 `UsageOverflow:true`，保留可表达的已知小计，
  不环绕/饱和，停止后续派发。单结果或保留正文超限仍保留经过验证的计数；
  复制响应 v2 拒绝旧 v1。原 `MaxTotalTokens` 是收到响应后的停止阈值，
  不是预先费用上限。
- 复制请求≤1MiB、会话 id≤128 UTF-8 字节、单结果1KiB–1MiB、保留逻辑预算
  1KiB–64MiB（默认16MiB，每行至少计1KiB）。这不是实际堆内存测量；耗尽
  预算停止后续任务，无法保留的已完成结果显式失败而不重跑。
- 当前阻塞适配器会使用 OS worker 线程，不是协程或实际供应商吞吐保证。
  `RunParallel` 保留给真正协程优先的非阻塞实现，本版本尚不可用。
  [实测范围与复现](docs/ParallelBlocking.md)。
- 遥测辅助函数（`EventJson`/`ResultJson`）包含消息内容；发往不受信接收端前请先
  脱敏。库本身不写任何日志。
- 不包含：供应商特有选项、Responses API、并行工具执行、分词器/费用估算、
  协程优先异步调度器、任意共享接口的跨线程执行。

## 本地验证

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

v3 锁保留原 AI commit；明确获取：
`wang get . --install ai --commit 8f399788638d2e9a82cd90e50114d86f3473a4e4 --reachable`。
离线 demo 或 API 生成器使用独立副本，将包 entry 临时设为
`examples/OfflineDemo.wang` 或 `tools/GenerateApi.wang` 后运行 `wang run .`；
当前 v3 加载器不允许嵌套独立源入口，完成后恢复 manifest。

全部测试使用离线合成夹具（脚本化模型、内存工具集与假 HTTP 传输）。不访问真实
供应商、TLS、网络或付费调用。此前 Windows amd64 + Wang 1.0.10 历史记录：VM、native 各53个通过。本次阻塞并行独立验证 Mac arm64 VM/WBC/native 各5个通过，未声明新 Windows 实跑。

MIT 协议。
[WBC 协程任务组](docs/CoroutineTaskGroup.md)：ADK 0.1.5 基于 Wang 1.1.0，实际 WBC 3/3 模拟异步补位、超时/取消排空、缺回包及 sink/source 边界。不宣称完整模型 RunParallel，不回退到源码 VM/native。

[有界操作协调账本](docs/OperationLedger.md)：ADK 0.1.4 基于 Wang 1.1.0，固定驻留额度、有序发布、精确终态租约及取消排空。实际受影响的纯账本 VM/WBC/native 各 4/4；单独的 WBC 真实任务终态补位/取消 1/1。不宣称完整 RunParallel 或供应商吞吐。

[限定 WBC 协程传输实测](integration/coroutine-probes/README.md) 独立验证就绪驱动补位、挂起重试/取消/不重放、持有拆分二进制帧；暂未开放 ADK 协程优先接口。

[Installed coroutine one-turn composition / 已安装单轮协程组合](integration/coroutine-probes/installed-consumer/README.md): actual strict WBC 8/32 concurrent in-flight, continuous refill and canonical HTTP/AI/session parsing; not full coroutine-first ADK API, TLS or production.

[Completion-owner coroutine integration / 终态完成队列实测](integration/coroutine-probes/completion-owner/README.md): six actual strict WBC modes including 8/32 continuous refill, worker panic without payload and StopOnError cancel/drain; scoped fixture only.

自定义 `Model` 的成功应答与 `wang-ai` 原始解析共用类型化校验（AI 精确依赖 ac668ff）。最终成功必须追加非空 assistant 消息；非法工具调用或会话追加失败在调用工具/下一轮模型前停止，保留已知用量与实际调用次数，空失败码不会自动重试。此为同步适配器契约修复，不代表协程支持。

当前规范使用 `Adk` 和 `Ai`，Ai 固定提交 `fb8a4df16ddcca99aa6eb3693f990cc36e5df5e9`。编译器 `1975465df82c` 下 CWANG=0 严格所有权检查与合成源 VM 61/61 通过；不调用真实服务。`RunParallelBlocking` 明确为阻塞 worker，暂不宣称完整协程 ADK。
