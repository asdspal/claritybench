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
    ;; FIX: Require admin authorization before changing fee recipient.
    ;; FIX: In Clarity, `contract-caller` preserves call-chain identity and
    ;; FIX: prevents arbitrary principals from mutating privileged configuration.
    (asserts! (is-eq contract-caller (var-get admin)) err-unauthorized)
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

