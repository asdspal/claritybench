Missing owner check on ft-mint?

## Summary

This vulnerability occurs when a function that mints fungible tokens does not verify that the caller is authorized to mint. Without an ownership or role check, any principal can create new supply, breaking token economics and allowing direct value extraction through inflation.

## Vulnerable Code

```clarity
(define-public (mint-reward (recipient principal) (amount uint))
  (begin
    (asserts! (var-get campaign-open) err-campaign-closed)
    (asserts! (> amount u0) err-zero-amount)
    (try! (ft-mint? reward-voucher amount recipient))
    (var-set total-minted (+ (var-get total-minted) amount))
    (ok true)))
```

## Why It's Dangerous in Clarity

Clarity makes authorization logic explicit through principals and deterministic control flow, so mint authority must be encoded directly in contract logic. If `ft-mint?` is callable without a caller guard, post-conditions cannot prevent inflation because the mint is internally valid from the contract’s perspective. Decidability makes this pattern straightforward to detect statically, but impact is critical if deployed.

## The Fix

```clarity
;; FIX: enforce privileged mint authority using contract-caller admin check.
;; FIX: this binds mint rights to explicit principal state in Clarity.
(asserts! (is-eq contract-caller (var-get admin)) err-not-admin)
(asserts! (var-get campaign-open) err-campaign-closed)
(asserts! (> amount u0) err-zero-amount)
(try! (ft-mint? reward-voucher amount recipient))
```

## Explanation

The fix gates minting with an explicit `contract-caller` admin equality check before executing `ft-mint?`. This aligns with Clarity’s principal model and enforces least privilege, ensuring only the configured admin principal can increase supply.

## Detection

Flag any public function that calls `ft-mint?` without a preceding ownership/role assertion tied to `contract-caller` (or a role map). The auditor should also check for mint functions that only validate amount or campaign state but not caller authority.

## References

- `clarity-docs-clean/cookbook_clarity_cryptography-and-security_contract-post-conditions.md`
- `repos/security-handbook/src/threat_model.md`

