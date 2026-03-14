No staleness check on price oracle data

## Summary

This vulnerability appears when a contract consumes oracle prices without verifying that the data is recent enough. Even if the oracle response is syntactically valid, stale prices can be replayed during volatile conditions, leading to incorrect position sizing, liquidation thresholds, or settlement values.

## Vulnerable Code

```clarity
(define-public (open-position (size uint) (collateral uint) (oracle <price-oracle-trait>))
  (begin
    (asserts! (not (var-get market-paused)) err-market-paused)
    (asserts! (> size u0) err-zero-size)
    (let ((px (unwrap! (contract-call? oracle get-price) err-oracle-failed)))
      (map-set positions contract-caller {
        size: size,
        collateral: collateral,
        entry-price: (get price px)
      })
```

## Why It's Dangerous in Clarity

Clarity’s decidable execution and explicit response types make oracle integrations auditable, but correctness still depends on enforcing freshness invariants in contract logic. A successful oracle call does not imply current data. In Stacks contracts, stale pricing can be exploited for deterministic economic attacks without violating type safety. Post-conditions constrain transfers, not semantic correctness of risk inputs like time-bounded market data.

## The Fix

```clarity
;; FIX: reject stale oracle values before using them in risk-sensitive logic.
;; FIX: Clarity's deterministic block-height makes freshness checks explicit.
;; FIX: This enforces bounded data age and prevents delayed-price manipulation.
(asserts! (<= (- block-height (get last-updated px)) (var-get max-price-age)) err-stale-price)
(map-set positions contract-caller {
  size: size,
  collateral: collateral,
  entry-price: (get price px)
})
```

## Explanation

The patch adds a bounded freshness check using `block-height` and oracle-provided update metadata before the price is consumed. This fail-closed guard ensures stale prices cannot be used to create or update sensitive financial state.

## Detection

Flag oracle-consuming functions that read price values and immediately use them in state transitions without validating age, round recency, or update height. The auditor should detect missing staleness assertions near `contract-call?` price fetches in margin, lending, liquidation, or swap logic.

## References

- `clarity-docs-clean/cookbook_clarity_cryptography-and-security_contract-post-conditions.md`
- `repos/security-handbook/src/threat_model.md`

