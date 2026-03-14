;; 004-post-condition-bypass
;; Swap escrow contract that releases STX after trade confirmation.
;; Clarity 2 compatible benchmark contract.

(define-constant err-not-maker (err u400))
(define-constant err-not-taker (err u401))
(define-constant err-invalid-state (err u402))
(define-constant err-zero-amount (err u403))

(define-data-var maker principal tx-sender)
(define-data-var taker (optional principal) none)
(define-data-var escrow-amount uint u0)
(define-data-var trade-open bool false)

(define-read-only (get-trade)
  (ok {
    maker: (var-get maker),
    taker: (var-get taker),
    amount: (var-get escrow-amount),
    open: (var-get trade-open)
  }))

(define-public (open-trade (amount uint))
  (begin
    (asserts! (is-eq contract-caller (var-get maker)) err-not-maker)
    (asserts! (not (var-get trade-open)) err-invalid-state)
    (asserts! (> amount u0) err-zero-amount)
    (try! (stx-transfer? amount tx-sender (as-contract tx-sender)))
    (var-set escrow-amount amount)
    (var-set taker none)
    (var-set trade-open true)
    (ok true)))

(define-public (accept-trade)
  (begin
    (asserts! (var-get trade-open) err-invalid-state)
    (asserts! (is-none (var-get taker)) err-invalid-state)
    (var-set taker (some contract-caller))
    (ok true)))

(define-public (finalize-trade)
  (let ((current-taker (var-get taker))
        (amount (var-get escrow-amount)))
    (asserts! (var-get trade-open) err-invalid-state)
    (match current-taker
      taker-principal (begin
        (asserts! (is-eq contract-caller taker-principal) err-not-taker)
        ;; FIX: enforce transfer success with try! instead of assuming
        ;; FIX: wallet post-conditions alone protect protocol-level state.
        ;; FIX: this guarantees state only mutates when payout succeeds.
        (try! (as-contract (stx-transfer? amount tx-sender taker-principal)))
        (var-set trade-open false)
        (var-set escrow-amount u0)
        (ok true))
      (err err-invalid-state))))

