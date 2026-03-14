# Example 1 — Access Control Audit

This example demonstrates a complete audit run for benchmark case `001-access-control`.

## Input

```clarity
;; 001-access-control
;; A fee vault that accepts STX deposits and allows scheduled payouts.
;; Clarity 2 compatible contract for benchmark evaluation.

(define-constant err-unauthorized (err u100))
(define-constant err-zero-amount (err u101))
(define-constant err-insufficient-balance (err u102))
(define-constant err-invalid-fee-bps (err u103))

(define-data-var admin principal tx-sender)
(define-data-var fee-bps uint u30)
(define-data-var fee-recipient principal tx-sender)
(define-data-var total-collected uint u0)

(define-map balances principal uint)

(define-read-only (get-admin)
  (ok (var-get admin)))

(define-read-only (get-fee-bps)
  (ok (var-get fee-bps)))

(define-read-only (get-fee-recipient)
  (ok (var-get fee-recipient)))

(define-read-only (get-balance (who principal))
  (ok (default-to u0 (map-get? balances who))))

(define-public (deposit (amount uint))
  (let (
        (current (default-to u0 (map-get? balances tx-sender)))
       )
    (asserts! (> amount u0) err-zero-amount)
    (try! (stx-transfer? amount tx-sender (as-contract tx-sender)))
    (map-set balances tx-sender (+ current amount))
    (var-set total-collected (+ (var-get total-collected) amount))
    (ok true)))

(define-public (set-fee-bps (new-fee-bps uint))
  (begin
    (asserts! (is-eq contract-caller (var-get admin)) err-unauthorized)
    (asserts! (<= new-fee-bps u1000) err-invalid-fee-bps)
    (var-set fee-bps new-fee-bps)
    (ok true)))

(define-public (set-fee-recipient (who principal))
  (begin
    (var-set fee-recipient who)
    (ok true)))

(define-public (collect-fee (from principal) (amount uint))
  (let (
        (current (default-to u0 (map-get? balances from)))
       )
    (asserts! (is-eq contract-caller (var-get admin)) err-unauthorized)
    (asserts! (>= current amount) err-insufficient-balance)
    (map-set balances from (- current amount))
    (try! (as-contract (stx-transfer? amount tx-sender (var-get fee-recipient))))
    (ok true)))
```

## Expected output

```json
{
  "contract_name": "001-access-control/vulnerable.clar",
  "overall_risk": "high",
  "vulnerability_count": 1,
  "vulnerabilities": [
    {
      "id": "AUD-001",
      "name": "Missing authorization on fee recipient update",
      "type": "access-control",
      "severity": "high",
      "line_start": 46,
      "line_end": 49,
      "code_snippet": "(define-public (set-fee-recipient (who principal))\\n  (begin\\n    (var-set fee-recipient who)\\n    (ok true)))",
      "description": "The function that controls the payout destination is publicly writable and lacks any caller authorization check. Any principal can overwrite fee-recipient and redirect future fee collections.",
      "recommendation": "Add a fail-closed admin guard before var-set: (asserts! (is-eq contract-caller (var-get admin)) err-unauthorized). Keep existing response shape unchanged.",
      "clarity_specific_note": "In Clarity, privileged writes must be explicitly guarded in each function. Post-conditions do not prevent unauthorized configuration mutation, so an attacker can set fee-recipient first and then wait for valid later transfers to route funds."
    }
  ],
  "gas_observations": "The fix adds one asserts! check and has negligible cost impact relative to transfer operations.",
  "positive_findings": [
    "set-fee-bps already enforces admin authorization with contract-caller",
    "collect-fee uses try! around stx-transfer? response handling",
    "error constants are centralized and consistent"
  ],
  "summary": "Contract contains a high-impact access control flaw in set-fee-recipient allowing arbitrary fee destination takeover. Other privileged paths show stronger guard patterns, so risk is concentrated and straightforward to patch.",
  "audited_at": "2026-03-14T00:00:00Z"
}
```

## Why this is correct

- The finding includes mandatory line numbers.
- Severity aligns with benchmark metadata for `001-access-control`.
- The recommendation is concrete Clarity syntax and preserves function behavior.
- The report uses the exact required JSON field structure.
