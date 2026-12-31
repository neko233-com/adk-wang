# Bounded operation coordinator / 有界操作协调账本

Wang 1.1.0, CWANG=0. ADK 0.1.4 exposes coordinator-local admission and
ordered publication for caller-owned operations. It does not launch tasks,
perform network I/O, run a Model or Toolset, or implement the full
coroutine-first RunParallel API. Keep mutable ledger state and leases on one
coordinator. Worker-local adapters and copied scalar/owned payloads remain
separate.

## Contract

- NewOperationLedger(owner, total, maxActive, maxReorder, activeBudget,
  orderedBudget, stopOnError, cancelOnError) accepts a caller-owned positive,
  non-reused coordinator identity. Two ledgers must not share this identity.
  The caller also owns one exact terminal notification for each admitted lease.
- 0–1,000,000 logical input operations, 1–256 resident active operations,
  maxActive–512 ordered ring entries. The core WBC live-task limit is shared
  with unrelated work; this ledger does not reserve core tasks or promise
  those slots are available.
- Active and ordered budgets are integer logical byte credits, bounded to
  64 MiB each. Every admission charges both. Terminal completion releases
  active credit; ordered publication retires the remaining result credit.
  This is not actual process RSS, an allocator cap or a bound on buffers
  outside the ledger. Do not allocate one session or task per logical input.
- TryAdmit(activeCharge, resultCredit) requires positive active charge and
  at least 256 result bytes. Refusal has no effects; distinguish permanent
  size/limit failures from ConcurrencyLimit, OrderBackpressure,
  ActiveByteBackpressure and OrderedByteBackpressure. Do not spin on refusal.
- Complete(lease, terminal) accepts exactly one matching owner/index/
  generation/worker lease. Duplicate, stale and foreign leases return false
  without affecting counters. A malformed terminal becomes InvalidTerminal
  with unknown accounting; a discarded oversized result still preserves
  known attempts, usage and wire count. Int64 overflow stops new admission
  and retains representable known subtotals, never wraps.
- TakeOrdered() publishes only the next input row, even when a later task
  finished first. A resident slot can be reused after terminal completion,
  while the reorder window still bounds unpublished results.
- RequestCancel() stops admission. TakeCancelTargets() gives each still-live
  lease at most once. Caller must cancel its exact Task/operation, observe
  terminal success/failure/cancellation, release real resources, then call
  Complete. StopOnError optionally stops later admission; CancelOnError
  optionally requests cancellation of the remaining active operations.
  A request to cancel is not a fabricated terminal completion.
- Snapshot().Finished means all admitted operations have reported terminal
  state and every admitted row has been published, with unadmitted input
  counted as Skipped only at that point. The caller must still close the
  actual completion owner, task handles and any transport resources.
- ModelAttempts and WireAttempts are known subtotals, not guaranteed HTTP
  charges or billing. Their completeness flags and usage flags are
  independent. Each valid terminal has at most 64 logical model steps,
  8 Generate attempts per step (512 total), 512 wire attempts, and bounded
  nonnegative exact-number token subtotals. Unknown outcomes are never
  automatically replayed.

## 实现与使用边界

账本只做协调线程上的额度、租约、终态和有序发布管理。使用正整数且不复用的
owner 标识；禁止跨任务共享可变账本、Model、Toolset 或 Policy。百万仅为逻辑
任务上限，不代表同时启动百万任务；驻留并发上限 256，重排槽位上限 512，且需
为其他协程预留语言运行时容量。每个额度最多 64 MiB，属于逻辑额度而不是内存
或实际 RSS 上限。任务终态释放活跃额度，有序提取结果释放保留额度。

重复、过期、外部租约拒绝且不改变计数。错误/取消时先停止接纳新任务，每条
仍活跃的取消租约仅返回一次；调用方负责真实取消、等待终态、清理及完成回报。
结果超出额度仍保留有效已知用量与调用次数，未知终态不自动重放。入队顺序与
完成顺序相互独立，完成后可补位，但必须受重排窗口及额度限制。此 API 不提供
网络、不执行模型，也不是完整的 RunParallel。

## Actual scoped verification

Installed physical Mac arm64 Wang 1.1.0 binary SHA256
c91f029a0c06ccb59a06b695a1cb67923c8db8f04a6536876f4df45727f9c72c,
CWANG=0. Exact Ai fb8a4df16ddcca99aa6eb3693f990cc36e5df5e9 from the
checked-in v3 lock (unchanged), acquired into an isolated temporary cache and
network disabled for verification. Affected four pure ledger tests passed
4/4 each source VM, complete WBC and stock native; strict ownership check
passed. The logical-million test admits only two real operations and
allocates four ring slots.

A separate WBC-only actual Task.Completions fixture passed 1/1: two resident
slots, three actual checked async continuations; the second completes and
the third refills/completes before the first pending gate. Publication
remains input-ordered, the first is explicitly cancelled and terminally
drained, all active/ordered logical credits return to zero, the actual
completion owner closes empty. Coordinator checks actual Task statuses
rather than fabricating completions. Source VM/native do not provide this
completion-owner API, so run this integration fixture only in WBC. No
synthetic delay is interpreted as provider throughput; no provider calls,
parallel Model execution, TLS, GPU, OS-thread-count or full RunParallel
claim.

Commands (only after installing the exact pinned dependencies):

    CWANG=0 wang check . --ownership
    CWANG=0 wang test tests/OperationLedger.test.wang --strict -j 1
    CWANG=0 wang test tests/OperationLedger.test.wang --strict --wbc -j 1
    CWANG=0 wang test tests/OperationLedger.test.wang --strict --native -j 1
    CWANG=0 wang test integration/operation-ledger/ActualWbc.test.wang --strict --wbc --wbc-timeout-ms 3000 -j 1

Existing RunParallelBlocking remains a different, synchronous blocking-worker
adapter; see [ParallelBlocking.md](ParallelBlocking.md). Historical integration
probe receipts are unchanged and are not requalified by this release of a
coordinator primitive.
