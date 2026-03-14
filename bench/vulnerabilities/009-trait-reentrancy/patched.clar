;; 009-trait-reentrancy
;; Savings vault that supports optional external strategy callbacks.
;; Clarity 2 compatible benchmark contract.

(use-trait strategy-hook-trait .strategy-hook-trait.strategy-hook-trait)

(define-constant err-zero-amount (err u900))
(define-constant err-insufficient-balance (err u901))

(define-map balances principal uint)
(define-data-var total-deposits uint u0)

(define-read-only (get-balance (who principal))
  (ok (default-to u0 (map-get? balances who))))

(define-read-only (get-total-deposits)
  (ok (var-get total-deposits)))

(define-public (deposit (amount uint))
  (let (
        (current (default-to u0 (map-get? balances tx-sender)))
       )
    ;; user deposits STX into the vault
    (asserts! (> amount u0) err-zero-amount)
    (try! (stx-transfer? amount tx-sender (as-contract tx-sender)))
    (map-set balances tx-sender (+ current amount))
    (var-set total-deposits (+ (var-get total-deposits) amount))
    (ok true)))

(define-public (withdraw-with-hook (amount uint) (hook <strategy-hook-trait>))
  (let (
        (current (default-to u0 (map-get? balances tx-sender)))
       )
    ;; user withdraws STX and optionally triggers strategy bookkeeping hook
    (asserts! (> amount u0) err-zero-amount)
    (asserts! (>= current amount) err-insufficient-balance)

    ;; FIX: apply checks-effects-interactions ordering before trait dispatch.
    ;; FIX: updating balance first prevents reentrant re-entry from reusing old state.
    ;; FIX: in Clarity, trait calls are explicit external interactions and must occur after local effects.
    (map-set balances tx-sender (- current amount))
    (var-set total-deposits (- (var-get total-deposits) amount))

    (try! (contract-call? hook before-withdraw tx-sender amount))
    (try! (as-contract (stx-transfer? amount tx-sender tx-sender)))
    (ok true)))

