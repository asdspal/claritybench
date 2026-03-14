;; 005-unauthorized-minting
;; Voucher token contract for campaign reward distribution.
;; Clarity 2 compatible benchmark contract.

(define-fungible-token reward-voucher)

(define-constant err-not-admin (err u500))
(define-constant err-campaign-closed (err u501))
(define-constant err-zero-amount (err u502))

(define-data-var admin principal tx-sender)
(define-data-var treasury principal tx-sender)
(define-data-var campaign-open bool true)
(define-data-var total-minted uint u0)

(define-map claimable principal uint)

(define-read-only (get-admin)
  (ok (var-get admin)))

(define-read-only (is-campaign-open)
  (ok (var-get campaign-open)))

(define-read-only (get-claimable (who principal))
  (ok (default-to u0 (map-get? claimable who))))

(define-read-only (get-total-minted)
  (ok (var-get total-minted)))

(define-public (set-campaign-open (open bool))
  (begin
    (asserts! (is-eq contract-caller (var-get admin)) err-not-admin)
    (var-set campaign-open open)
    (ok true)))

(define-public (set-claimable (user principal) (amount uint))
  (begin
    (asserts! (is-eq contract-caller (var-get admin)) err-not-admin)
    (map-set claimable user amount)
    (ok true)))

(define-public (mint-reward (recipient principal) (amount uint))
  (begin
    ;; FIX: enforce privileged mint authority using contract-caller admin check.
    ;; FIX: this binds mint rights to explicit principal state in Clarity.
    (asserts! (is-eq contract-caller (var-get admin)) err-not-admin)
    (asserts! (var-get campaign-open) err-campaign-closed)
    (asserts! (> amount u0) err-zero-amount)
    (try! (ft-mint? reward-voucher amount recipient))
    (var-set total-minted (+ (var-get total-minted) amount))
    (ok true)))

(define-public (claim)
  (let ((amount (default-to u0 (map-get? claimable contract-caller))))
    (asserts! (var-get campaign-open) err-campaign-closed)
    (asserts! (> amount u0) err-zero-amount)
    (map-set claimable contract-caller u0)
    (try! (ft-mint? reward-voucher amount contract-caller))
    (var-set total-minted (+ (var-get total-minted) amount))
    (ok true)))

