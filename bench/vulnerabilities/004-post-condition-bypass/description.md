Insufficient post-conditions on token transfers

## Summary

This vulnerability occurs when contract logic assumes wallet or transaction post-conditions are sufficient and therefore does not enforce internal success checks before mutating state. If a transfer call fails or is not properly handled, protocol state can still advance as if funds were moved, causing settlement inconsistencies.

## Vulnerable Code

```clarity
(define-public (finalize-trade)
  (let ((current-taker (var-get taker))
        (amount (var-get escrow-amount)))
    (asserts! (var-get trade-open) err-invalid-state)
    (match current-taker
      taker-principal (begin
        (asserts! (is-eq contract-caller taker-principal) err-not-taker)
        (as-contract (stx-transfer? amount tx-sender taker-principal))
        (var-set trade-open false)
        (var-set escrow-amount u0)
        (ok true))
```

## Why It's Dangerous in Clarity

Clarity post-conditions are powerful for constraining asset outflows, but they are not a substitute for protocol-level control flow checks. In Clarity’s decidable, explicit response model, transfer operations should be handled directly so state transitions only occur after confirmed success. Relying on external post-condition assumptions can produce deterministic but incorrect state updates if transfer outcomes are ignored.

## The Fix

```clarity
;; FIX: enforce transfer success with try! instead of assuming
;; FIX: wallet post-conditions alone protect protocol-level state.
;; FIX: this guarantees state only mutates when payout succeeds.
(try! (as-contract (stx-transfer? amount tx-sender taker-principal)))
(var-set trade-open false)
(var-set escrow-amount u0)
```

## Explanation

`try!` enforces fail-closed execution by propagating transfer errors immediately and aborting the state update path. This keeps the contract’s internal settlement invariants aligned with actual token movement, which is the correct Clarity security pattern even when transaction-level post-conditions are present.

## Detection

Flag functions that perform transfer calls and then update critical state without wrapping the transfer in `try!`, `unwrap!`, or equivalent response checks. The auditor should also flag comments or patterns indicating trust in post-conditions alone for application-level correctness.

## References

- `clarity-docs-clean/cookbook_clarity_cryptography-and-security_contract-post-conditions.md`
- `repos/security-handbook/src/threat_model.md`

