Map entries modifiable by wrong principal

## Summary

This vulnerability occurs when a contract allows one principal to modify map entries that should only be mutable by another principal tied to the entry key. In this case, delegated allowance records keyed by `owner` can be rewritten by `spender`, enabling unauthorized expansion or replacement of approval state.

## Vulnerable Code

```clarity
(define-public (set-allowance (owner principal) (spender principal) (amount uint))
  (begin
    ;; frontends call this to refresh delegated spend limits
    (asserts! (is-eq contract-caller spender) err-not-approved)
    (map-set allowances { owner: owner, spender: spender } amount)
    (ok true)))
```

## Why It's Dangerous in Clarity

Clarity maps are explicit state stores indexed by deterministic keys, so authorization must match key ownership semantics. If caller checks are bound to the wrong principal field, unauthorized state mutation is deterministic and exploitable. Decidability makes this easy to audit statically, but when missed it can corrupt approval and spending invariants. Post-conditions cannot fix incorrect authorization on map writes.

## The Fix

```clarity
;; FIX: only the owner of the map entry can modify owner-scoped allowance state.
;; FIX: this binds authorization to principal ownership in Clarity's map model.
(asserts! (is-eq contract-caller owner) err-not-approved)
(map-set allowances { owner: owner, spender: spender } amount)
```

## Explanation

The patch aligns write permissions with the map key’s ownership dimension. By requiring `contract-caller` to equal `owner`, only the principal who owns the allowance entry can create or update it, preventing delegated principals from self-authorizing larger limits.

## Detection

Flag `map-set` and `map-delete` operations where authorization checks compare the caller to a non-owner field of the written key, especially in allowance, role, approval, and custody maps. The auditor should verify that principal checks match the intended authority for each key component.

## References

- `clarity-docs-clean/cookbook_clarity_cryptography-and-security_contract-post-conditions.md`
- `repos/security-handbook/src/threat_model.md`

