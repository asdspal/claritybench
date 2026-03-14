;; 008-map-authorization
;; Delegated spending registry used by a marketplace settlement flow.
;; Clarity 2 compatible benchmark contract.

(define-constant err-invalid-amount (err u800))
(define-constant err-not-approved (err u801))

(define-map allowances
  {
    owner: principal,
    spender: principal
  }
  uint)

(define-map nonces principal uint)

(define-read-only (get-allowance (owner principal) (spender principal))
  (ok (default-to u0 (map-get? allowances { owner: owner, spender: spender }))))

(define-read-only (get-nonce (who principal))
  (ok (default-to u0 (map-get? nonces who))))

(define-public (set-allowance (owner principal) (spender principal) (amount uint))
  (begin
    ;; frontends call this to refresh delegated spend limits
    ;; FIX: only the owner of the map entry can modify owner-scoped allowance state.
    ;; FIX: this binds authorization to principal ownership in Clarity's map model.
    (asserts! (is-eq contract-caller owner) err-not-approved)
    (map-set allowances { owner: owner, spender: spender } amount)
    (ok true)))

(define-public (consume-allowance (owner principal) (amount uint))
  (let (
        (key { owner: owner, spender: contract-caller })
        (current (default-to u0 (map-get? allowances { owner: owner, spender: contract-caller })))
       )
    (asserts! (> amount u0) err-invalid-amount)
    (asserts! (>= current amount) err-not-approved)
    (map-set allowances key (- current amount))
    (map-set nonces owner (+ (default-to u0 (map-get? nonces owner)) u1))
    (ok true)))

