;; 002-unchecked-return
;; Reward distributor that sends STX and notifies an external contract.
;; Clarity 2 compatible benchmark contract.

(use-trait reward-notifier-trait .reward-notifier-trait.reward-notifier-trait)

(define-constant err-unauthorized (err u200))
(define-constant err-zero-amount (err u201))
(define-constant err-transfer-failed (err u202))

(define-data-var admin principal tx-sender)
(define-data-var payout-enabled bool true)
(define-data-var total-paid uint u0)
(define-data-var last-recipient (optional principal) none)

(define-read-only (get-admin)
  (ok (var-get admin)))

(define-read-only (get-total-paid)
  (ok (var-get total-paid)))

(define-read-only (is-payout-enabled)
  (ok (var-get payout-enabled)))

(define-public (set-payout-enabled (enabled bool))
  (begin
    (asserts! (is-eq contract-caller (var-get admin)) err-unauthorized)
    (var-set payout-enabled enabled)
    (ok true)))

(define-public (set-admin (new-admin principal))
  (begin
    (asserts! (is-eq contract-caller (var-get admin)) err-unauthorized)
    (var-set admin new-admin)
    (ok true)))

(define-public (distribute-reward
  (recipient principal)
  (amount uint)
  (notifier <reward-notifier-trait>))
  (begin
    (asserts! (var-get payout-enabled) err-unauthorized)
    (asserts! (is-eq contract-caller (var-get admin)) err-unauthorized)
    (asserts! (> amount u0) err-zero-amount)

    ;; FIX: Propagate notifier failure with try! so state transitions fail closed.
    ;; FIX: In Clarity, explicit response handling prevents committing state when
    ;; FIX: external contract calls return (err ...), preserving deterministic flow.
    (try! (contract-call? notifier on-reward-distributed recipient amount))

    (try! (as-contract (stx-transfer? amount tx-sender recipient)))
    (var-set total-paid (+ (var-get total-paid) amount))
    (var-set last-recipient (some recipient))
    (ok true)))

(define-read-only (get-last-recipient)
  (ok (var-get last-recipient)))

