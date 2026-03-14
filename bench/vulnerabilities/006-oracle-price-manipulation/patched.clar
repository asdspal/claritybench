;; 006-oracle-price-manipulation
;; Margin position manager using an external oracle price feed.
;; Clarity 2 compatible benchmark contract.

(use-trait price-oracle-trait .price-oracle-trait.price-oracle-trait)

(define-constant err-not-admin (err u600))
(define-constant err-market-paused (err u601))
(define-constant err-zero-size (err u602))
(define-constant err-oracle-failed (err u603))
(define-constant err-stale-price (err u604))

(define-data-var admin principal tx-sender)
(define-data-var market-paused bool false)
(define-data-var max-price-age uint u144)

(define-map positions
  principal
  {
    size: uint,
    collateral: uint,
    entry-price: uint
  })

(define-read-only (get-market-config)
  (ok {
    paused: (var-get market-paused),
    max-price-age: (var-get max-price-age)
  }))

(define-read-only (get-position (trader principal))
  (ok (map-get? positions trader)))

(define-public (set-market-paused (paused bool))
  (begin
    (asserts! (is-eq contract-caller (var-get admin)) err-not-admin)
    (var-set market-paused paused)
    (ok true)))

(define-public (set-max-price-age (age uint))
  (begin
    (asserts! (is-eq contract-caller (var-get admin)) err-not-admin)
    (var-set max-price-age age)
    (ok true)))

(define-public (open-position (size uint) (collateral uint) (oracle <price-oracle-trait>))
  (begin
    ;; records position using latest reported oracle mark price
    (asserts! (not (var-get market-paused)) err-market-paused)
    (asserts! (> size u0) err-zero-size)
    (let ((px (unwrap! (contract-call? oracle get-price) err-oracle-failed)))
      ;; FIX: reject stale oracle values before using them in risk-sensitive logic.
      ;; FIX: Clarity's deterministic block-height makes freshness checks explicit.
      ;; FIX: This enforces bounded data age and prevents delayed-price manipulation.
      (asserts! (<= (- block-height (get last-updated px)) (var-get max-price-age)) err-stale-price)
      (map-set positions contract-caller {
        size: size,
        collateral: collateral,
        entry-price: (get price px)
      })
      (ok true))))

