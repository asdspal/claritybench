# Clarity Cost Model (Clarity 2 / Stacks)

This reference supports the [`clarity-optimizer`](../SKILL.md) skill and focuses on **behavior-preserving** cost optimization.

## 1) How runtime costs are calculated

Clarity is decidable, so costs are bounded and analyzable before deployment.

In practice, cost analysis should account for:

- **Runtime cost units** (interpreter execution work)
- **Read count** (number of DB reads)
- **Read length (bytes)** (size of read payloads)
- **Write count** (number of DB writes)
- **Write length (bytes)** (size of written payloads)

Clarinet exposes these through REPL/runtime tools:

- `::toggle_costs` for automatic per-expression cost display
- `::get_costs <expr>` for targeted measurement
- `::trace <expr>` for call-flow and hotspot discovery

This aligns with [`clarinet_validation-and-analysis.md`](../../../../clarity-docs-clean/clarinet_validation-and-analysis.md), where cost analysis and tracing are core runtime-analysis workflows.

## 2) Cost table for common operations (practical impact)

> Note: absolute units can vary by context and payload size. Use Clarinet to measure exact values for your contract. The table below is a **relative optimization guide**.

| Operation | Relative runtime impact | Read/Write impact | Notes |
|---|---:|---:|---|
| `map-get?` | Medium | +1 read | Repeating in same function is a common waste source. |
| `map-set` / `map-insert` / `map-delete` | High | +1 write each | Writes are expensive; batch or avoid redundant writes. |
| `var-get` | Low | often minimal | Much cheaper than map lookups; useful for config constants. |
| `var-set` | Medium | +1 write | Avoid duplicate writes to same value. |
| `contract-call?` | High | context dependent | Includes call overhead + callee logic cost. |
| `stx-transfer?` | Medium/High | state update | Always keep response handling; do not optimize by removing checks. |
| `ft-transfer?` | Medium/High | token state write | Cost increases with additional checks/wrappers. |
| `nft-transfer?` | Medium/High | token state write | Similar profile to FT transfer. |
| `len` / `element-at?` on lists | Low/Medium | none | Usually cheap, but repeated inside complex expressions adds up. |
| `map` / `filter` / `fold` over lists | Medium/High | none by itself | Bounded list size helps, but each pass multiplies compute. |
| String/buffer transforms (`concat`, slicing, hashing prep) | Medium | size dependent | Expensive when repeated or operating on larger values. |

## 3) Expensive vs cheap patterns

### Expensive patterns

- Re-reading the same map entry several times in one public function.
- Calling `contract-call?` repeatedly for values that can be fetched once.
- Running `map` + `filter` + `map` chains over the same list when one pass can suffice.
- Doing repeated tuple field extraction from repeated `map-get?` expressions.
- Writing to multiple maps before guard checks (wastes writes on failing paths).

### Cheap(er) patterns

- Single `map-get?` cached in `let`, then reusing extracted fields.
- Early fail-fast checks with `asserts!` before expensive reads/writes/calls.
- Consolidating related updates to reduce unnecessary intermediary writes.
- Reusing computed values (`publish-time`, thresholds, indices) via local bindings.

## 4) Real cost patterns from production contracts

### A) Storage-path write pipeline in Pyth storage

In [`pyth-storage-v4.clar`](../../../../repos/stacks-pyth-bridge/contracts/pyth-storage-v4.clar), function [`write-batch-entry`](../../../../repos/stacks-pyth-bridge/contracts/pyth-storage-v4.clar:74) shows a realistic high-cost path:

- External threshold fetch via `contract-call?`
- Block-time fetch via `get-stacks-block-info?`
- Validation guards
- `map-set` into [`prices`](../../../../repos/stacks-pyth-bridge/contracts/pyth-storage-v4.clar:15)
- Event emission
- `map-set` into [`timestamps`](../../../../repos/stacks-pyth-bridge/contracts/pyth-storage-v4.clar:25)

Optimization lesson: cache all reused values once, and avoid duplicate state reads before the write path.

### B) Reward-cycle map-heavy operations in PoX

In [`pox-4.clar`](../../../../repos/clarinet/components/clarinet-format/tests/golden-intended/pox-4.clar), functions like [`add-pox-addr-to-ith-reward-cycle`](../../../../repos/clarinet/components/clarinet-format/tests/golden-intended/pox-4.clar:456) and [`stack-increase`](../../../../repos/clarinet/components/clarinet-format/tests/golden-intended/pox-4.clar:1529) demonstrate:

- Multiple map lookups/writes in one transaction path
- Fold-based iterative updates over bounded lists
- Repeated validation logic before state transitions

Optimization lesson: map operations dominate; reducing even a small number of repeated lookups per cycle iteration yields meaningful savings.

### C) Governance call gating in oracle reads

In [`pyth-oracle-v4.clar`](../../../../repos/stacks-pyth-bridge/contracts/pyth-oracle-v4.clar), routines such as [`verify-and-update-price-feeds`](../../../../repos/stacks-pyth-bridge/contracts/pyth-oracle-v4.clar:31) combine governance checks, decoder calls, storage writes, and fee transfers.

Optimization lesson: inter-contract calls are expensive and should not be duplicated unless semantics require fresh values.

## 5) How Clarinet measures and validates optimization

Use this workflow for reproducible optimization:

1. **Static safety first**
   - `clarinet check`
   - Ensure no type/trait regressions.

2. **Capture baseline costs**
   - In REPL, run `::get_costs (contract-call? .your-contract your-fn ...)`
   - Save runtime/read/write metrics for baseline.

3. **Apply behavior-preserving refactor**
   - Prefer local caching and guard-order improvements.

4. **Re-run cost measurement**
   - Compare runtime + read/write deltas.

5. **Verify semantic equivalence**
   - Keep same return shape (`ok`/`err`), state transitions, and event behavior.

For reproducible integration scenarios against real chain state, use mainnet simulation patterns described in [`clarinet_mainnet-execution-simulation.md.md`](../../../../clarity-docs-clean/clarinet_mainnet-execution-simulation.md.md).

## 6) Optimizer safety checklist

Before accepting an optimization:

- No authorization logic changes
- No changed order where order is semantically relevant
- No dropped error branches
- No changed token/STX transfer semantics
- No modified tuple schema or response types
- No changes to observable events unless explicitly allowed

If an optimization risks behavioral change, return it as a warning and do not apply automatically.
