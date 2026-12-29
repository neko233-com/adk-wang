# Scoped real WBC coroutine transport probes (not ADK RunParallel)

These are standalone synthetic integration probes for Wang's checked
coroutine executor, **not** the ADK production asynchronous Model/Toolset or a
new public application API. The normal ADK source remains explicit
`RunParallelBlocking` / `RunSerialBatch`; unqualified `RunParallel` is
reserved for an actual coroutine-first implementation.

No provider, credentials, paid call, user database or external service. Python
standard-library loopback peers accept exact fixed synthetic requests, own
random ports, terminate/clean exact children and temporary generated test
files. The Wang worker only uses checked cooperative tasks and readiness;
the coordinator currently owns connect/send/close and may block briefly while
admitting sockets or waiting for a completion channel. A worker does not call
Task.Launch, synchronous sleep/receive or blocking TCP I/O. These narrow
probes are independent of the ADK package dependency graph and deliberately
avoid claiming generic HTTP parser, full model loop, TLS or platform parity.

## Exact observed scopes

* Compiler SHA256
  `c41f70dc8da4d9a4049cfa65264d08faf47ed4f84ed7658d9164a2d98f661d88`
  (Wang core readiness public2c23a276), physical Mac arm64, CWANG=0, strict
  actual WBC only. RefillPeer1/1: ten synthetic short HTTP POSTs accepted
  and completed, peer peak eight in flight, index7 completes and ninth
  request arrives **before** first slow index0 completes. Exact fixed
  short response checked in fresh owned bytes after await, ordered
  reconstruction. This is readiness-driven refill, not a full HTTP parser.
* Same compiler RetryPeer3/3: synthetic complete exact HTTP429 response
  with Retry-After:1, coordinator admits `Task.AfterMs(1000)`, a separate
  checked coroutine actually parks awaiting it. Independent peer observes
  second exact POST after 1.007s original run / 1.005s relocated harness;
  cancellation during parked delay and accepted POST disconnect before
  response each observe exactly one POST and no retry. The cancellation
  test waits beyond the retry window. This does not use a fake timer or
  synchronous worker sleep, nor claim provider billing/semantic retry
  guarantees. Direct same-coroutine input readiness then local timer
  producer remains strict `E_TASK_DEADLINE` on both pins, retained separately
  as RejectedLocalTimer.template.wang (do not run it).
* Compiler SHA256
  `29e23fafa98e85de4dddd9f8b95931b59e6a187cd963fb6e53822a7e03d9b680`
  with checked frame-owned bytes and portable timer. HeldBytesPeer2/2 actual
  WBC: ten synthetic jobs at peak eight, ninth before slow first completes,
  original owned 8194B buffer across repeated await-readiness operations,
  exact8193-byte binary pattern over 2048B fragments with peer delay;
  good observed60 await iterations, mixed53 original/54 relocated,
  one truncated4096B EOF classified without publishing partial result,
  no replay. This is raw binary only, not HTTP framing validation.

The historical full installed candidate on c41 and HTTP405bed77 failed pre-I/O `E_VIRTUAL_SIGNATURE`; the subsequent static-only core fix and portable HTTP root split now permit the exact [installed ADK+AI+HTTP one-turn coroutine composition](installed-consumer/README.md). Actual strict WBC four modes, including peak 8 and 32, continuous refill, split UTF-8 canonical parser/session accounting and cancel/no replay. No production ADK coroutine API yet.

Run only the relevant probe using a pinned executable; optional expected SHA
refuses another compiler. Python is maintainer test peer only, not app dependency.

```sh
WANG_GATE_COMPILER=/path/to/wang WANG_GATE_EXPECTED_SHA=c41f70dc8da4d9a4049cfa65264d08faf47ed4f84ed7658d9164a2d98f661d88 python3 integration/coroutine-probes/RefillPeer.py
WANG_GATE_COMPILER=/path/to/wang WANG_GATE_EXPECTED_SHA=c41f70dc8da4d9a4049cfa65264d08faf47ed4f84ed7658d9164a2d98f661d88 python3 integration/coroutine-probes/RetryPeer.py retry
WANG_GATE_COMPILER=/path/to/wang WANG_GATE_EXPECTED_SHA=29e23fafa98e85de4dddd9f8b95931b59e6a187cd963fb6e53822a7e03d9b680 python3 integration/coroutine-probes/HeldBytesPeer.py mixed
```

Retry modes: retry, cancel, unknown. Held bytes modes: good, mixed. Omit mode
to exercise the small relevant cohort. No GitHub Actions, no million-task
loads, no production performance or native/source VM parity claim.

[Allocation-free int64 terminal owner + fixed operation ledger](completion-owner/README.md): exact corrected compiler actual six downstream synthetic model modes including missing-payload panic and observed StopOnError cancellation/drain; no production RunParallel or secure provider claim.
