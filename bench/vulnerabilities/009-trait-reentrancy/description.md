Reentrancy via trait dispatch

## Summary

This vulnerability occurs when a contract performs an external trait call before updating internal state in a sensitive flow. A malicious hook contract can call back into the original contract while balances still reflect pre-withdraw values, allowing repeated withdrawals or inconsistent accounting.

## Vulnerable Code

```clarity
(define-public (withdraw-with-hook (amount uint) (hook <strategy-hook-trait>))
  (let (
        (current (default-to u0 (map-get? balances tx-sender)))
       )
    (asserts! (> amount u0) err-zero-amount)
    (asserts! (>= current amount) err-insufficient-balance)

    (try! (contract-call? hook before-withdraw tx-sender amount))
    (try! (as-contract (stx-transfer? amount tx-sender tx-sender)))

    (map-set balances tx-sender (- current amount))
```

## Why It's Dangerous in Clarity

Clarity removes many EVM-style ambiguities, but trait dispatch is still an explicit external interaction boundary. If local effects are applied after `contract-call?`, a callback can re-enter public functions with stale state assumptions. Decidability helps detect call ordering statically, yet protocol safety still depends on checks-effects-interactions discipline. Post-conditions constrain asset movement but do not inherently prevent reentrant logic abuse across composable contract calls.

## The Fix

```clarity
;; FIX: apply checks-effects-interactions ordering before trait dispatch.
;; FIX: updating balance first prevents reentrant re-entry from reusing old state.
;; FIX: in Clarity, trait calls are explicit external interactions and must occur after local effects.
(map-set balances tx-sender (- current amount))
(var-set total-deposits (- (var-get total-deposits) amount))

(try! (contract-call? hook before-withdraw tx-sender amount))
(try! (as-contract (stx-transfer? amount tx-sender tx-sender)))
```

## Explanation

The patch updates critical accounting state before any external trait call, so reentrant callbacks observe reduced balance and cannot reuse pre-withdraw limits. This enforces safe interaction ordering and preserves vault invariants under composed contract execution.

## Detection

Flag public functions where `contract-call?` to a trait/contract occurs before state-reducing writes in withdraw, transfer, or settlement paths. The auditor should identify call-before-effects ordering when the same principal can re-enter and hit stale `map-get?` or `var-get` checks.

## References

- `clarity-docs-clean/cookbook_clarity_cryptography-and-security_contract-post-conditions.md`
- `repos/security-handbook/src/threat_model.md`

