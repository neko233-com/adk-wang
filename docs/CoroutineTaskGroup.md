# WBC coroutine task group / WBC 协程任务组

ADK 0.1.5 exposes RunCoroutineTaskGroup on checked Wang WBC. It uses the
core Task.Completions owner and the bounded OperationLedger to coordinate
real nonblocking worker continuations, not synchronous blocking-worker waves.
This is a generic copied-operation entry point, not the full ADK Model /
Toolset / Policy coroutine RunParallel API. Source VM and native AOT do not
provide Task.Completions; there is no serial, blocking, source or AOT fallback.
Wang 1.1.0, CWANG=0.

## Usage and ownership

Provide three synchronous, bounded, coordinator-local adapters:

- CoroutineTaskSource.Read(index) lazily returns CoroutineTaskInput with
  Ok, Code and Payload. Exactly one Read happens for an admitted logical input.
  A refusal or oversized request is completed locally without worker launch.
- CoroutineTaskLauncher.Launch(token, index, request, reply) must immediately
  return the one checked named async Task (or exact nonblocking timer) it
  launched for this admission. No synchronous/model/transport work inside the
  launcher, arbitrary mutable captures or fake terminal notification. Worker
  owns its own local state, receives copied request/scalar values and the
  supplied token/channel. Emit at most one copied result using TrySend and do
  not close/retain the shared reply channel. Returned handles must belong to
  the current checked root/image and never be reused. This is a trusted adapter
  contract, not a security boundary; a refused returned handle is cancelled
  and joined, and an arbitrary uncooperative external callback cannot be
  forcibly interrupted by this API.
- CoroutineTaskSink.Publish(index, ok, code, payload) receives input-ordered
  terminal results as scalar/copied fields. False stops further deliveries,
  cancels outstanding work and still drains every admitted lease. Delivered
  counts only accepted sink results; Published includes retired results that
  were not delivered because the sink refused.

The copied reply wire format is canonical index LF code LF payload. Empty
code denotes worker success; nonempty codes are 1–64 ASCII letters, digits,
underscore or hyphen. EncodeCoroutineTaskReply bounds payload and returns
empty string for invalid input. A worker may implement this exact wire shape
using its own checked supported operations or send an already prepared wire
value; arbitrary worker code is not implied by this helper. The coordinator
revalidates index, code, payload and size. Missing/duplicate result from a
ready worker is explicit failure. Invalid or foreign replies stop the group;
the core terminal event, not the channel payload, owns failure/cancellation
publication. No automatic replay. Worker success/failure does not imply
provider-token or wire-attempt accounting; this generic group deliberately
does not invent either.

DefaultCoroutineTaskGroupConfig provides 8 active slots, 16 reorder slots,
64 KiB request and result bounds, 2 MiB active and 2 MiB ordered logical
credit budgets, 60-second cooperative group deadline, and 50ms bounded
coordinator completion wait. Accepted ranges: 1–256 active tasks,
maxActive–512 reorder slots, 1 byte–1 MiB request/result, at most 64 MiB per
logical credit budget, deadline 1–60,000ms and poll 1–1,000ms. Maximum
logical input 1,000,000 (no allocation of a million Task/session/result
objects). Each admission reserves 1096 + MaxRequestBytes + MaxResultBytes
active bytes and 256 + MaxResultBytes ordered bytes. These are conservative
logical charges, not physical heap or RSS limits. Source/sink/launcher
must bound their own allocations and work. The ledger's identity ownerId
must be positive and never reused within the owning coordinator root.

The caller supplies an external CancellationToken, which the group observes
without cancelling it. The internal time-limited token belongs to the group.
Cancellation or deadline stops admission, cancels exact resident tasks and
drains the actual core completion owner; Ready/Failed/Cancelled are
discriminated, and Join only follows the terminal notification for tracked
handles. StopOnError prevents later admission; CancelOnError optionally
cancels remaining active jobs when a terminal failure also stops admission.
A deadline is cooperative, not hard preemption of arbitrary callbacks.
No worker waits synchronously on the coordinator. Results remain strictly
input-ordered even when a later completion releases a resident slot and
allows refill first. Exact sink/transport failures are never retried secretly.

## 中文边界

此 API 是 WBC 真协程的通用复制任务协调入口，不是完整的 ADK Model/Toolset/Policy
异步 RunParallel。协调线程独占输入源、launcher、输出 sink、账本及真实任务句柄；
worker 仅接收已检验的复制数据与允许的任务资源，不共享任意可变类/接口，不以同步
或阻塞执行伪装协程。输入按需读取，结果按输入顺序交付，住留并发补位与结果重排
分别受限。取消或超时停止接纳并取消真实驻留任务、观察实际终态并排空；sink 拒绝
停止后续交付，但仍退休已接纳的所有结果。百万仅为逻辑任务数，最多 256 个实际
驻留任务、512 个重排槽，每类逻辑额度最多 64 MiB，不宣称物理 RSS 或供应商吞吐。
调用方保留对输入、输出、传输和实际分配的所有权。非 WBC 路径没有该入口的运行
支持，不能用原生阻塞线程或串行执行回退。

## Actual scoped verification

Physical Mac arm64 installed Wang 1.1.0 binary SHA256
c91f029a0c06ccb59a06b695a1cb67923c8db8f04a6536876f4df45727f9c72c,
CWANG=0. Exact Ai public commit fb8a4df16ddcca99aa6eb3693f990cc36e5df5e9
manifest Git 0f80389f4b060197309d101dc9f0d3bd1e7d601a and source Git
b82b590b2082234cdf7fad03c9d3092977a18a2b copied into a private local-path
validation package, no network or credentials. The production manifest and
v3 lock are still pinned; this network-free fixture is exact dependency source
proof, not a new independent installed-lock qualification.

    CWANG=0 wang test integration/task-group/ActualWbc.test.wang --strict --wbc --wbc-timeout-ms 3000 -j 1

Actual complete WBC 3/3 passed, 0 unsupported/skipped, empty stderr:

- Two resident tasks, three real checked async continuations. Worker-local
  0/1500ms timer awaits; the third launch occurs before the 500ms group
  deadline while the first timer is pending. Second and third complete
  successfully; first explicitly cancelled by group timeout. Actual
  3 admitted, 3 published, 2 succeeded, 1 failed/cancelled, ordered
  delivery, all owner entries and logical credits retired.
- A ready worker with no payload is MissingTaskResult, not a blocked
  receive or fabricated success. StopOnError + CancelOnError cancels the
  other resident peer; 2 admitted/published, 2 failed, third skipped,
  no timeout or replay.
- Sink refusal retires 2 admitted rows with no accepted delivery and no
  further input; oversized source produces a single error row with zero
  worker launches. All owner and ledger resources drain.

Early fixture tests with a Task stored in a launcher class were explicitly
refused E_TASK_FIELD_IDENTITY; final fixture has no Task or Channel field
and every timer is worker-local. No production source/core guard was relaxed.
These are synthetic asynchronous timer gates, not real API/provider traffic,
OS worker count, network/TLS throughput, unrestricted concurrent model
calls or a native/source coroutine proof. Earlier OperationLedger pure
VM/WBC/native receipts and historical transport probes remain separately
version-bound. See [OperationLedger.md](OperationLedger.md) and
[ParallelBlocking.md](ParallelBlocking.md).
