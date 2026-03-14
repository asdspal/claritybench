Contract owner stored in modifiable data var

## Summary

This vulnerability occurs when the contract’s privileged owner/admin principal is stored in mutable state and can be changed without proper authorization checks. An attacker can overwrite the admin key and gain full control over privileged functions such as treasury updates, fee controls, or emergency switches.

## Vulnerable Code

```clarity
(define-public (set-admin (new-admin principal))
  (begin
    ;; allows rotating operational key used for admin actions
    (var-set admin new-admin)
    (ok true)))
```

## Why It's Dangerous in Clarity

Clarity makes principal-based authorization explicit, so any privileged data var write must be guarded by caller checks. If admin identity is mutable without access control, takeover is deterministic and complete. Decidability makes this straightforward to detect during static review, but impact is severe because downstream protected functions still look correct while the trust anchor has already been replaced. Post-conditions do not protect role state integrity.

## The Fix

```clarity
;; FIX: restrict admin rotation to the current admin principal.
;; FIX: this prevents arbitrary takeover of privileged contract state.
(asserts! (is-eq contract-caller (var-get admin)) err-not-admin)
(var-set admin new-admin)
```

## Explanation

The fix enforces that only the current admin principal may rotate admin state. This preserves the intended trust chain in Clarity’s principal model and prevents arbitrary callers from rewriting the contract’s authority root.

## Detection

Flag any `var-set` on admin/owner/guardian principals where no prior `asserts!` (or equivalent) ties `contract-caller` to the current authority state. The auditor should also detect contracts where privileged guard checks exist elsewhere but the authority variable itself is writable by untrusted callers.

## References

- `clarity-docs-clean/cookbook_clarity_cryptography-and-security_contract-post-conditions.md`
- `repos/security-handbook/src/threat_model.md`

