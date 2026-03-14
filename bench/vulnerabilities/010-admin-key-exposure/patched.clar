;; 010-admin-key-exposure
;; Fee router for protocol payouts and treasury configuration.
;; Clarity 2 compatible benchmark contract.

(define-constant err-not-admin (err u1000))
(define-constant err-zero-amount (err u1001))

(define-data-var admin principal tx-sender)
(define-data-var treasury principal tx-sender)
(define-data-var fees-enabled bool true)

(define-read-only (get-admin)
  (ok (var-get admin)))

(define-read-only (get-treasury)
  (ok (var-get treasury)))

(define-read-only (is-fees-enabled)
  (ok (var-get fees-enabled)))

(define-public (set-admin (new-admin principal))
  (begin
    ;; FIX: restrict admin rotation to the current admin principal.
    ;; FIX: this prevents arbitrary takeover of privileged contract state.
    (asserts! (is-eq contract-caller (var-get admin)) err-not-admin)
    (var-set admin new-admin)
    (ok true)))

(define-public (set-treasury (new-treasury principal))
  (begin
    (asserts! (is-eq contract-caller (var-get admin)) err-not-admin)
    (var-set treasury new-treasury)
    (ok true)))

(define-public (set-fees-enabled (enabled bool))
  (begin
    (asserts! (is-eq contract-caller (var-get admin)) err-not-admin)
    (var-set fees-enabled enabled)
    (ok true)))

(define-public (collect-fee (amount uint))
  (begin
    ;; protocol caller sends fee amount to treasury
    (asserts! (var-get fees-enabled) err-not-admin)
    (asserts! (> amount u0) err-zero-amount)
    (try! (stx-transfer? amount tx-sender (var-get treasury)))
    (ok true)))

