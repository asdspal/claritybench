Ignoring (err) Return Values from Contract Calls

## Summary

This vulnerability happens when a contract makes an external `contract-call?` but does not handle the response and continues execution as if the call succeeded. If the callee returns `(err ...)`, the caller can still perform downstream transfers and state updates, causing accounting drift and inconsistent protocol behavior.

## Vulnerable Code

```clarity
(define-public (distribute-reward
  (recipient principal)
  (amount uint)
  (notifier <reward-notifier-trait>))
  (begin
    (asserts! (var-get payout-enabled) err-unauthorized)
    (asserts! (is-eq contract-caller (var-get admin)) err-unauthorized)
    (asserts! (> amount u0) err-zero-amount)

    (contract-call? notifier on-reward-distributed recipient amount)

    (try! (as-contract (stx-transfer? amount tx-sender recipient)))
```

## Why It's Dangerous in Clarity

Clarity’s response types are explicit, so ignoring a `(response ...)` value is a concrete, auditable failure mode rather than an ambiguous runtime pattern. Decidability makes this pattern highly detectable during static review, but if left in production it still creates real risk: a failed external notifier call can be silently bypassed while funds are transferred and local state is committed. Post-conditions can constrain asset outflows but do not guarantee application-level invariants like “notification succeeded before payout.”

## The Fix

```clarity
;; FIX: Propagate notifier failure with try! so state transitions fail closed.
;; FIX: In Clarity, explicit response handling prevents committing state when
;; FIX: external contract calls return (err ...), preserving deterministic flow.
(try! (contract-call? notifier on-reward-distributed recipient amount))

(try! (as-contract (stx-transfer? amount tx-sender recipient)))
```

## Explanation

`try!` immediately returns the error from the external call if it fails, preventing later transfer and state updates from executing. This preserves intended sequencing in Clarity’s explicit response model and ensures failed dependencies cannot be silently ignored.

## Detection

Flag any `contract-call?` (or token transfer call) whose return value is not consumed by `try!`, `unwrap!`, `asserts!`, `match`, or equivalent response handling before subsequent state changes. The auditor should specifically detect “ignored response followed by `var-set`, `map-set`, transfer, or success return.”

## References

- `clarity-docs-clean/cookbook_clarity_cryptography-and-security_contract-post-conditions.md`
- `repos/security-handbook/src/threat_model.md`

