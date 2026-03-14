;; 003-principal-confusion
;; Treasury vault with owner-managed withdrawals.
;; Clarity 2 compatible benchmark contract.

(define-constant err-not-owner (err u300))
(define-constant err-zero-amount (err u301))

(define-data-var owner principal tx-sender)
(define-data-var withdrawals-enabled bool true)
(define-data-var total-deposits uint u0)
(define-data-var total-withdrawals uint u0)

(define-map user-deposits principal uint)

(define-read-only (get-owner)
  (ok (var-get owner)))

(define-read-only (get-user-deposit (who principal))
  (ok (default-to u0 (map-get? user-deposits who))))

(define-read-only (get-stats)
  (ok {
    deposits: (var-get total-deposits),
    withdrawals: (var-get total-withdrawals),
    enabled: (var-get withdrawals-enabled)
  }))

(define-public (set-withdrawals-enabled (enabled bool))
  (begin
    (asserts! (is-eq contract-caller (var-get owner)) err-not-owner)
    (var-set withdrawals-enabled enabled)
    (ok true)))

(define-public (deposit (amount uint))
  (let (
        (current (default-to u0 (map-get? user-deposits tx-sender)))
       )
    (asserts! (> amount u0) err-zero-amount)
    (try! (stx-transfer? amount tx-sender (as-contract tx-sender)))
    (map-set user-deposits tx-sender (+ current amount))
    (var-set total-deposits (+ (var-get total-deposits) amount))
    (ok true)))

(define-public (withdraw-to (recipient principal) (amount uint))
  (begin
    ;; owner can route treasury payouts to any recipient
    (asserts! (var-get withdrawals-enabled) err-not-owner)
    ;; FIX: Use contract-caller, not tx-sender, for authorization boundary.
    ;; FIX: In Clarity, contract-caller preserves immediate call context and
    ;; FIX: prevents delegated-call confusion where tx-sender may be unrelated.
    (asserts! (is-eq contract-caller (var-get owner)) err-not-owner)
    (asserts! (> amount u0) err-zero-amount)
    (try! (as-contract (stx-transfer? amount tx-sender recipient)))
    (var-set total-withdrawals (+ (var-get total-withdrawals) amount))
    (ok true)))

