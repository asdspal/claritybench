Misuse of tx-sender vs contract-caller

## Summary

This vulnerability appears when authorization relies on `tx-sender` in a context where `contract-caller` is the correct security boundary. If contract logic is invoked through another contract, `tx-sender` can reflect a different principal than the immediate caller, which can break intended trust assumptions and allow unauthorized behavior under delegated or proxied call flows.

## Vulnerable Code

```clarity
(define-public (withdraw-to (recipient principal) (amount uint))
  (begin
    ;; owner can route treasury payouts to any recipient
    (asserts! (var-get withdrawals-enabled) err-not-owner)
    (asserts! (is-eq tx-sender (var-get owner)) err-not-owner)
    (asserts! (> amount u0) err-zero-amount)
    (try! (as-contract (stx-transfer? amount tx-sender recipient)))
    (var-set total-withdrawals (+ (var-get total-withdrawals) amount))
    (ok true)))
```

## Why It's Dangerous in Clarity

Clarity has an explicit principal model, and confusing `tx-sender` with `contract-caller` creates authorization ambiguity that is deterministic but still exploitable in real integrations. Since Clarity is decidable, this pattern can be statically identified, but if not fixed it can invalidate protocol assumptions when contracts compose. Post-conditions can constrain asset movement but do not repair a flawed caller-auth decision in privileged state transitions.

## The Fix

```clarity
;; FIX: Use contract-caller, not tx-sender, for authorization boundary.
;; FIX: In Clarity, contract-caller preserves immediate call context and
;; FIX: prevents delegated-call confusion where tx-sender may be unrelated.
(asserts! (is-eq contract-caller (var-get owner)) err-not-owner)
```

## Explanation

Using `contract-caller` binds authorization to the direct invoker of the public function, which matches ownership checks for privileged operations in composable contract systems. This removes principal confusion and keeps withdrawal control aligned with intended admin authority.

## Detection

Flag privileged functions that gate admin actions with `tx-sender` instead of `contract-caller`, especially when the function mutates critical state or moves funds. The auditor should mark any authorization check where caller semantics do not match the intended trust boundary in inter-contract call paths.

## References

- `clarity-docs-clean/cookbook_clarity_cryptography-and-security_contract-post-conditions.md`
- `repos/security-handbook/src/threat_model.md`

