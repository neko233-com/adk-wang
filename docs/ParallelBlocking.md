# Blocking-worker concurrency / 阻塞 worker 并行

`RunParallelBlocking` is a deliberate intermediate synchronous adapter, not
the future coroutine-first `RunParallel`. The old sequential behavior is
`RunSerialBatch` / `RunSerialBatchGuarded` (migrate old names; there is no
silent serial alias named Parallel).

Coordinator-local launcher pattern (adapt the owned Model/Toolset/Policy):

```wang
fn Worker(request:string, reply:Channel<string>) {
    const model = new MyModel {};
    const tools = new MyTools {};
    const policy = new MyPolicy {};
    reply.Send(Adk.ExecuteBlockingParallelJob(request, model, tools, policy));
}
class Launcher implements Adk.BlockingParallelLauncher {
    fn Launch(token:CancellationToken, request:string, reply:Channel<string>) -> Task {
        return Task.LaunchScopedWith(token, Worker, request, reply);
    }
}
const config = Adk.DefaultParallelConfig();
config.MaxWorkers = 8;
const result = Adk.RunParallelBlocking(tasks, new Launcher {}, Adk.DefaultConfig(), config);
```

The launcher is called only on the coordinator. It must return the one scoped
Task it launched using the provided token and channel; it must not run the model
itself, retain the channel, or launch extra tasks. Arbitrary launcher code is
trusted, not a security boundary. The request and response are copied,
versioned, index-checked JSON. Only the named worker receives copied values;
do not capture borrowed or shared interfaces/classes. Each worker owns its
adapters, policy, fresh session and all per-call state. Existing explicit model
retry settings are separate from the scheduler (no automatic batch replay).
Timeout is cooperative: blocking implementations must bound their own I/O.

Source gate: exact public parent db065ca033fd3ed2b9212187d4f67ddfcd7ac278, AOT/VM
compiler Wang1.0.10 SHA256
`b0b70e536c15cfb93a9718e68f0fd65470ee0edc696f9b744ae5f0246e9d0c5e`,
Mac arm64, CWANG=0; exact AI dependency commit
`8f399788638d2e9a82cd90e50114d86f3473a4e4` restored via explicit branch-reachable
v3 acquisition in fresh private HOME, no revision refresh; subsequent gates
with Git network disabled. Actual new fixture `tests/ActualParallel.test.wang`
5/5 each VM, WBC and stock native (the renamed existing serial batch8/8 VM and stock native): genuine two independent Model.Generate
calls overlap at a rendezvous, two waves, ordered outcomes/events/token totals;
wrong index and missing/cancelled outcomes; zero/invalid/batch caps;
oversized result and retained budget fail closed; StopOnError drains admitted
wave, no replay. A separate early prototype using int32 Channel fields failed
WBC `E_CHANNEL_FIELD_IDENTITY`; this is not masked by the int64 barrier fixture.
An early List<Task> prototype failed WBC invalid handle; current actual
implementation owns each Task on a bounded lexical stack, max64 wave depth.
Future typed Task storage and continuous refill are separate work.

## Synthetic Mac blocking observation (not provider throughput)

Exact `integration/ParallelBenchmark.wang`, 128 synthetic jobs at each
requested width, each Model.Generate sleeps20ms, no network, no real API calls.
The fixture used a temporary ordinary declared package entry (restore original
manifest afterward), exact installed dependency, stock0 Mac arm64 Mach-O SHA
`8070519c2bb940ba18a0a12ec212ace8fafca49f61eee29adbcf198c941c62bd`.
All128 succeeded at every width; peak active Generate intervals measured using
ordered channel start/end events, not OS thread counts.

| MaxWorkers | Actual peak calls | Elapsed (ms) | Second run peak calls | Second elapsed (ms) | Sampled OS thread rows peak |
|---:|---:|---:|---:|---:|---:|
| 1 | 1 | 3075.080 | 1 | 3092.629 | 2 |
| 8 | 8 | 415.897 | 8 | 423.261 | 9 |
| 32 | 27 | 230.066 | 27 | 227.934 | 28 |
| 64 | 38 | 121.732 | 37 | 127.157 | 39 |

First run whole-process max RSS74,498,048 bytes from macOS `time -l`.
Second run sampled only the benchmark process with `ps -M -p PID`, 110
observations, max39 rows including main. These are sampled thread rows, not a
precise OS thread lifetime count. Actual peak is smaller than configured64;
this is two small synthetic observations and not guaranteed real-world
scaling, CPU throughput, network performance, Linux/Windows native execution,
or genuine coroutine parking. It demonstrates why the blocking path is
explicitly named; future coroutine-first execution must release worker capacity
during real asynchronous I/O and independently verify in-flight requests.

To reproduce the benchmark without modifying any installed dependency or user
checkout, use a private copy with this exact lock and installed custody. Set
its `wang.toml` entry to `integration/ParallelBenchmark.wang` (temporary copy
only), then `CWANG=0 wang build-bin . --target macos -o <owned-output>`; run the
resulting `adk-wang` ordinary program. No toolchain fallback or external C
dependency. Do not invoke a provider, use a credential, or run one million
jobs to interpret the batch cap; larger task lists need intentional result
budgeting and queue/backpressure.

## Accounting follow-up

The v2 copied response preserves known model attempts, logical steps and token
subtotals even when bounded output content or retained content is discarded.
The v1 envelope is refused. Missing/invalid/cancelled worker outcomes explicitly
mark attempts/usage incomplete; checked aggregate overflow keeps a representable
known subtotal and stops admission, never wraps or silently becomes zero.
ModelAttempts counts Generate calls, not guaranteed HTTP requests or charges.
MaxTotalTokens is a post-response threshold, not pre-admission spend. Exact
current stock compiler b0b70e53: affected blocking fixture6/6 each VM/WBC/native;
known fake3/2/5 usage and one invocation retained despite both independent
output budgets, synthetic overflow retains9.2e18 known subtotal and third
exact row, stops before fourth. Direct retry/telemetry/sequential/serial
positives5/5 VM; retry logical step1/Generate invocations2, usage subtotal17
and incomplete first response. Prior benchmark above is historical source
5770576, not rerun for accounting. No real provider or coroutine claims.
