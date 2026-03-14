;; 007-stx-transfer-unchecked
;; Simple escrow settlement contract for OTC deals.
;; Clarity 2 compatible benchmark contract.

(define-constant err-not-buyer (err u700))
(define-constant err-not-seller (err u701))
(define-constant err-invalid-state (err u702))
(define-constant err-zero-amount (err u703))

(define-data-var buyer principal tx-sender)
(define-data-var seller principal 'ST000000000000000000002AMW42H)
(define-data-var escrowed uint u0)
(define-data-var is-funded bool false)
(define-data-var is-settled bool false)

(define-read-only (get-state)
  (ok {
    buyer: (var-get buyer),
    seller: (var-get seller),
    escrowed: (var-get escrowed),
    funded: (var-get is-funded),
    settled: (var-get is-settled)
  }))

(define-public (set-seller (who principal))
  (begin
    (asserts! (is-eq contract-caller (var-get buyer)) err-not-buyer)
    (asserts! (not (var-get is-funded)) err-invalid-state)
    (var-set seller who)
    (ok true)))

(define-public (fund-escrow (amount uint))
  (begin
    ;; buyer funds escrow before seller can settle
    (asserts! (is-eq contract-caller (var-get buyer)) err-not-buyer)
    (asserts! (not (var-get is-funded)) err-invalid-state)
    (asserts! (> amount u0) err-zero-amount)
    (try! (stx-transfer? amount tx-sender (as-contract tx-sender)))
    (var-set escrowed amount)
    (var-set is-funded true)
    (ok true)))

(define-public (release-to-seller)
  (let ((amount (var-get escrowed)))
    ;; seller marks delivery and receives escrowed STX
    (asserts! (is-eq contract-caller (var-get seller)) err-not-seller)
    (asserts! (var-get is-funded) err-invalid-state)
    (asserts! (not (var-get is-settled)) err-invalid-state)
    ;; FIX: enforce transfer success so settlement state cannot commit on failure.
    ;; FIX: Clarity requires explicit response handling for safe asset flows.
    ;; FIX: try! propagates (err ...) from stx-transfer? and aborts state changes.
    (try! (as-contract (stx-transfer? amount tx-sender (var-get seller))))
    (var-set is-settled true)
    (var-set escrowed u0)
    (ok true)))

