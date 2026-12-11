# Optional Domain Modules

Adopt a module **only** when the repository audit shows concrete evidence of that failure mode. Skipping inapplicable modules keeps `AGENTS.md` thin and avoids unnecessary ceremony.

| Module | Adopt when the repo has... | Skip when... |
| :--- | :--- | :--- |
| **Module A: Performance & Benchmarking** | Latency/throughput SLAs, hot-path engines, compilers, databases, or heavy data pipelines | Standard CRUD web apps, admin UIs, scripts, or glue services without tight performance budgets |
| **Module B: Persisted Formats & Wire Compatibility** | Storage engines, custom binary/file formats, versioned event streams, or long-lived public wire protocols | Ephemeral stateless tools or simple ORM apps already covered by standard DB migrations |
| **Module C: High-Stakes Concurrency & Formal Models** | Consensus, distributed locks/schedulers, financial ledgers, or subtle concurrent state machines | Conventional request/response apps without custom concurrency protocols |

---

## Module A: Performance & Benchmarking Contracts (`docs/PROFILING.md`)

1. **Separate binding requirements from back-of-the-envelope estimates:**
   - Clearly label approximate design rationale as non-binding estimates; never treat an estimate in prose as a hard SLA.
2. **Require four fields on every numerical acceptance criterion:**
   - **Unit:** `ms`, `µs`, `B`, `%`, `ops/s`.
   - **Aggregate / percentile:** median of repeated alternating runs' `p99` (or `p95`/`p50`). Never gate on raw wall-clock `max` across thousands of calls on a general-purpose OS subject to scheduling jitter.
   - **Workload:** dataset size, input distribution, concurrency, build profile (`--release` / production build).
   - **Measurement window & host condition:** warmup iterations, sample count/duration, quiet-host constraint.
3. **Parallel correctness, serial benchmarks:**
   - Run correctness checks in parallel, but execute wall-clock/CPU benchmarks **serially** behind a simple lockfile (e.g., `flock` / lock directory) or dedicated CI stage on a quiet host (1-minute load average below physical core count).
   - If the host is noisy, mark the result `inconclusive` rather than attributing preemption spikes to code changes.
4. **Artifact discipline:**
   - Write raw benchmark dumps, flamegraphs, and profiles under Git-ignored `tmp/runs/<run>/`.
   - Record concise verification lines (`criterion | observed | pass/fail/inconclusive | commit SHA | evidence path`) in the **PR description** or canonical ledger in `docs/PROFILING.md`.

---

## Module B: Persisted Formats & Wire Compatibility (`docs/PERSISTENCE.md`)

1. Document every persisted file format, event envelope, and schema version contract in `docs/PERSISTENCE.md`.
2. Commit **versioned golden fixtures** (`tests/fixtures/v1/`, `v2/`, ...) for every supported legacy format.
3. Enforce automated **round-trip & compatibility tests**:
   - `decode(encode(x)) == x` for current version via property-based tests.
   - All legacy golden fixtures decode cleanly into the current domain representation.
4. Enforce **atomic rollback / crash injection tests**: inject I/O errors or cancellation at every write boundary and assert bit-exact state and version preservation.
5. Map all persisted schema, serializer, and migration paths to CI **one-way-door** gates.

---

## Module C: High-Stakes Concurrency & Formal Design Models

1. **Stateful model-based testing:** Build a reference state machine and run randomized command sequences (`proptest-state-machine`, `hypothesis.stateful`, `fast-check` `fc.commands`) asserting invariants after every transition.
2. **Deterministic simulation:** Abstract time, network delivery, and randomness behind injectable interfaces so concurrency interleavings replay deterministically from a failing seed.
3. **Design-level formal specification:** For protocols with subtle liveness/safety hazards (consensus, distributed transactions, lock-free structures), maintain a small executable model (TLA+, Lean, or statechart spec) alongside the code and verify changes against it before implementing.
