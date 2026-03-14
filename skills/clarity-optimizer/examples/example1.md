# Example 1: Redundant Map Reads Optimization

## Input

```clarity
(define-constant ERR-NOT-FOUND (err u100))
(define-constant ERR-INSUFFICIENT (err u101))

(define-map balances principal { amount: uint, last-updated: uint })

(define-public (spend (who principal) (cost uint))
  (begin
    (asserts! (is-some (map-get? balances who)) ERR-NOT-FOUND)
    (asserts!
      (>= (get amount (unwrap-panic (map-get? balances who))) cost)
      ERR-INSUFFICIENT
    )
    (map-set balances
      who
      {
        amount: (- (get amount (unwrap-panic (map-get? balances who))) cost),
        last-updated: burn-block-height
      }
    )
    (ok (map-get? balances who))
  )
)
```

## Output

```json
{
  "contract_name": "example-balance-ledger",
  "estimated_cost_reduction": "18%",
  "optimizations": [
    {
      "id": "OPT-001",
      "category": "high",
      "location": "spend",
      "original_code": "(asserts! (is-some (map-get? balances who)) ERR-NOT-FOUND)\\n(asserts! (>= (get amount (unwrap-panic (map-get? balances who))) cost) ERR-INSUFFICIENT)\\n(map-set balances who { amount: (- (get amount (unwrap-panic (map-get? balances who))) cost), last-updated: burn-block-height })\\n(ok (map-get? balances who))",
      "optimized_code": "(let ((entry (unwrap! (map-get? balances who) ERR-NOT-FOUND)))\\n  (asserts! (>= (get amount entry) cost) ERR-INSUFFICIENT)\\n  (let ((updated { amount: (- (get amount entry) cost), last-updated: burn-block-height }))\\n    (map-set balances who updated)\\n    (ok (some updated))))",
      "explanation": "Cache the map entry once in a let binding and reuse it for checks and update construction. This removes repeated map-get? calls while preserving the same not-found and insufficient-balance behavior.",
      "estimated_saving": "Removes 3 redundant map reads in the same execution path and reduces runtime interpreter work."
    },
    {
      "id": "OPT-002",
      "category": "medium",
      "location": "spend",
      "original_code": "(ok (map-get? balances who))",
      "optimized_code": "(ok (some updated))",
      "explanation": "Return the already computed updated tuple instead of re-reading storage immediately after map-set.",
      "estimated_saving": "Eliminates one post-write map read and avoids unnecessary read-length overhead."
    }
  ],
  "summary": "Primary savings come from caching map reads and reusing computed tuples. Behavior is preserved: missing entries still return ERR-NOT-FOUND, insufficient balances still return ERR-INSUFFICIENT, and successful calls return updated balance data.",
  "warning": "No behavior-changing optimizations detected in this patch."
}
```

## Why this is safe

- Authorization and error branches are unchanged.
- State transition is identical: same key updated, same arithmetic, same block-height assignment.
- Response shape remains compatible: successful branch still returns updated balance data wrapped in `ok`.
