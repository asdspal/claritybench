Missing Authorization Check on Admin Function

## Summary

This vulnerability occurs when a privileged configuration function can be called by any principal instead of only an authorized admin. In this case, the contract lets any caller replace the fee recipient address, which allows attackers to redirect future fee withdrawals to themselves.

## Vulnerable Code

```clarity
(define-public (set-fee-recipient (who principal))
  (begin
    (var-set fee-recipient who)
    (ok true)))
```

## Why It's Dangerous in Clarity

Clarity contracts are human-readable and decidable, so this class of bug is highly detectable yet still high impact when missed. The Stacks principal model is explicit, and privileged state transitions must be protected with checks on `contract-caller` or an equivalent role control. Post-conditions constrain asset movement during transaction execution, but they do not replace missing authorization logic on configuration writes; if an attacker can set a fee destination first, later valid transfers can still be redirected.

## The Fix

```clarity
(define-public (set-fee-recipient (who principal))
  (begin
    ;; FIX: Require admin authorization before changing fee recipient.
    ;; FIX: In Clarity, `contract-caller` preserves call-chain identity and
    ;; FIX: prevents arbitrary principals from mutating privileged configuration.
    (asserts! (is-eq contract-caller (var-get admin)) err-unauthorized)
    (var-set fee-recipient who)
    (ok true)))
```

## Explanation

The patch enforces an authorization guard before mutating privileged state. Using `contract-caller` aligns with Clarity’s principal model and blocks unauthorized callers from changing protocol-critical configuration, while preserving all original functionality for legitimate admin operations.

## Detection

Look for public functions that update admin variables, treasury targets, fee recipients, role maps, or upgrade pointers without a preceding authorization check. The auditor should flag any privileged write path where `asserts!` (or equivalent) does not bind the caller to admin/role state and where response handling makes unauthorized state changes possible.

## References

- `clarity-docs-clean/cookbook_clarity_cryptography-and-security_contract-post-conditions.md`
- `repos/security-handbook/src/threat_model.md`

