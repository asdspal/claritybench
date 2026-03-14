Not checking stx-transfer? return value

## Summary

This vulnerability occurs when a contract performs `stx-transfer?` but ignores the `(response ...)` result and continues updating state as if the transfer succeeded. If the transfer fails, settlement flags and accounting can still change, creating inconsistencies that attackers can exploit.

## Vulnerable Code

```clarity
(define-public (release-to-seller)
  (let ((amount (var-get escrowed)))
    (asserts! (is-eq contract-caller (var-get seller)) err-not-seller)
    (asserts! (var-get is-funded) err-invalid-state)
    (asserts! (not (var-get is-settled)) err-invalid-state)
    (as-contract (stx-transfer? amount tx-sender (var-get seller)))
    (var-set is-settled true)
    (var-set escrowed u0)
    (ok true)))
```

## Why It's Dangerous in Clarity

In Clarity, transfer functions explicitly return `(ok ...)` or `(err ...)`, so ignoring the response is a deterministic logic error, not an ambiguous runtime edge case. Decidability makes the pattern easy to detect statically, but if deployed it can still corrupt protocol invariants by committing state after failed payments. Post-conditions can restrict outflows, yet they do not replace required in-contract response handling for correctness.

## The Fix

```clarity
;; FIX: enforce transfer success so settlement state cannot commit on failure.
;; FIX: Clarity requires explicit response handling for safe asset flows.
;; FIX: try! propagates (err ...) from stx-transfer? and aborts state changes.
(try! (as-contract (stx-transfer? amount tx-sender (var-get seller))))
(var-set is-settled true)
(var-set escrowed u0)
```

## Explanation

Using `try!` enforces fail-closed semantics: any transfer error is returned immediately and subsequent state updates do not execute. This keeps escrow state aligned with real STX movement and preserves settlement integrity.

## Detection

Flag any `stx-transfer?` call whose response is not consumed by `try!`, `unwrap!`, `match`, or equivalent error handling before `var-set`, `map-set`, or success return statements. The auditor should prioritize transfer-then-state patterns in escrow, payout, and fee-routing logic.

## References

- `clarity-docs-clean/cookbook_clarity_cryptography-and-security_contract-post-conditions.md`
- `repos/security-handbook/src/threat_model.md`

