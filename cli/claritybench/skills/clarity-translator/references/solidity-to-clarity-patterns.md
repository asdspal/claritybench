# Solidity → Clarity Translation Patterns

This reference expands the translation rules from [`SKILL.md`](../SKILL.md). It is designed for migrations from Solidity/EVM to Clarity 2 on Stacks.

## 1) Extended Mapping Table

| Solidity | Clarity | Example |
|---|---|---|
| `msg.sender` | `tx-sender` or `contract-caller` | `(asserts! (is-eq tx-sender owner) ERR-NOT-AUTH)` |
| `require(cond, "msg")` | `asserts!` + explicit error | `(asserts! cond ERR-INVALID)` |
| `revert()` | `(err uXXX)` | `(err u1001)` |
| `constructor(...)` | deploy-time vars/constants or guarded initializer | `(define-data-var initialized bool false)` |
| `mapping(k => v)` | `define-map` with typed key/value | `(define-map balances {account: principal} {amount: uint})` |
| `event Transfer(...)` | `print` tuple | `(print {event: "transfer", from: sender, to: recipient, amount: amount})` |
| `modifier onlyOwner` | inline/private guard | `(asserts! (is-eq tx-sender (var-get owner)) ERR-NOT-OWNER)` |
| inheritance | traits + flattening | `(define-trait token-trait ...)` |
| `for (...)` | bounded list ops (`fold`, `map`, `filter`) | `(fold update-fn users initial-state)` |
| `uint256` / `int256` | `uint` / `int` | `(define-data-var supply uint u0)` |
| `address` | `principal` | function parameters typed as `principal` |
| ERC-20 | SIP-010 | implement SIP-010 method set |
| ERC-721 | SIP-009 | implement SIP-009 NFT method set |
| `payable` | explicit `stx-transfer?` | `(try! (stx-transfer? amount tx-sender recipient))` |
| `view` / `pure` | `define-read-only` | `(define-read-only (get-balance (who principal)) ...)` |
| `external` / `public` | `define-public` | `(define-public (transfer ... ) ...)` |
| `internal` / `private` | `define-private` | `(define-private (only-owner) ...)` |

## 2) Pattern Examples

### Authorization (`msg.sender`, `modifier`, `require`)

Solidity:

```solidity
modifier onlyOwner() {
    require(msg.sender == owner, "not owner");
    _;
}
```

Clarity:

```clarity
(define-constant ERR-NOT-OWNER (err u100))
(define-data-var owner principal tx-sender)

(define-private (assert-owner)
  (asserts! (is-eq tx-sender (var-get owner)) ERR-NOT-OWNER))
```

### Mapping State

Solidity:

```solidity
mapping(address => uint256) public balances;
```

Clarity:

```clarity
(define-map balances {account: principal} {amount: uint})

(define-read-only (get-balance (account principal))
  (default-to u0 (get amount (map-get? balances {account: account}))))
```

### Events

Solidity:

```solidity
emit Transfer(from, to, amount);
```

Clarity:

```clarity
(print {event: "transfer", from: from, to: to, amount: amount})
```

## 3) ERC-20 → SIP-010 Full Translation Example

```clarity
;; Minimal SIP-010-style fungible token implementation
(define-constant contract-owner tx-sender)
(define-constant ERR-NOT-AUTH (err u100))
(define-constant ERR-INSUFFICIENT-BALANCE (err u101))
(define-constant ERR-BAD-AMOUNT (err u102))

(define-fungible-token claritybench-token)

(define-data-var token-uri (optional (string-utf8 256)) none)

(define-read-only (get-name) (ok "ClarityBench Token"))
(define-read-only (get-symbol) (ok "CBT"))
(define-read-only (get-decimals) (ok u6))
(define-read-only (get-token-uri) (ok (var-get token-uri)))
(define-read-only (get-total-supply) (ok (ft-get-supply claritybench-token)))
(define-read-only (get-balance (who principal)) (ok (ft-get-balance claritybench-token who)))

(define-public (transfer (amount uint) (sender principal) (recipient principal) (memo (optional (buff 34))))
  (begin
    (asserts! (> amount u0) ERR-BAD-AMOUNT)
    (asserts! (is-eq tx-sender sender) ERR-NOT-AUTH)
    (try! (ft-transfer? claritybench-token amount sender recipient))
    (match memo to-print (print to-print) 0x)
    (print {event: "transfer", amount: amount, from: sender, to: recipient})
    (ok true)))

(define-public (mint (amount uint) (recipient principal))
  (begin
    (asserts! (is-eq tx-sender contract-owner) ERR-NOT-AUTH)
    (try! (ft-mint? claritybench-token amount recipient))
    (print {event: "mint", amount: amount, to: recipient})
    (ok true)))
```

## 4) ERC-721 → SIP-009 Full Translation Example

```clarity
;; Minimal SIP-009-style NFT implementation
(define-constant contract-owner tx-sender)
(define-constant ERR-NOT-AUTH (err u200))
(define-constant ERR-NOT-TOKEN-OWNER (err u201))

(define-non-fungible-token cb-nft uint)
(define-data-var last-token-id uint u0)

(define-read-only (get-last-token-id) (ok (var-get last-token-id)))
(define-read-only (get-owner (id uint)) (ok (nft-get-owner? cb-nft id)))

(define-public (mint (recipient principal))
  (let ((next-id (+ (var-get last-token-id) u1)))
    (asserts! (is-eq tx-sender contract-owner) ERR-NOT-AUTH)
    (try! (nft-mint? cb-nft next-id recipient))
    (var-set last-token-id next-id)
    (print {event: "mint", id: next-id, to: recipient})
    (ok next-id)))

(define-public (transfer (id uint) (sender principal) (recipient principal))
  (begin
    (asserts! (is-eq tx-sender sender) ERR-NOT-AUTH)
    (try! (nft-transfer? cb-nft id sender recipient))
    (print {event: "transfer", id: id, from: sender, to: recipient})
    (ok true)))
```

## 5) Common DeFi Pattern Translation Notes

Grounded by production-style patterns in `repos/stacks-pyth-bridge/contracts/*.clar` and large-format contracts such as `repos/clarinet/components/clarinet-format/tests/golden-intended/alex-transfer.clar`.

### AMM (x*y=k)

- Keep reserves in explicit `define-data-var` / `define-map` state.
- Replace implicit ETH receipts with explicit `stx-transfer?` or SIP-010 transfers.
- Enforce slippage bounds via `asserts!` at entry points.
- Emit swap traces with `print` tuples.

### Lending

- Store positions/collateral in typed maps (no dynamic nested mappings).
- Convert liquidation loops into bounded list operations.
- Keep oracle reads explicit and freshness-checked (similar to trait-based oracle flow patterns in Pyth contracts).

### Oracle Integration

- Use traits (`define-trait` / `use-trait`) to abstract data source contracts.
- Gate execution-flow assumptions before data usage (`try!` all cross-contract calls).
- Propagate response errors; do not mask failed oracle reads.

## 6) Anti-Patterns to Avoid During Translation

- Literal one-to-one syntax conversion without semantic review.
- Using `tx-sender` everywhere; prefer `contract-caller` where immediate-caller semantics are required.
- Dropping events/logs instead of converting to structured `print` output.
- Ignoring return values of `stx-transfer?`, `ft-transfer?`, `nft-transfer?`, or `contract-call?`.
- Reproducing proxy upgradeability assumptions; Clarity contracts are immutable.
- Translating unbounded loops directly (invalid in Clarity).

## 7) Manual Review Checklist

Always flag:

1. Inheritance-heavy Solidity architectures.
2. Assembly/Yul blocks.
3. Callback-based cross-contract designs.
4. Dynamic loop logic requiring protocol redesign.
5. Complex role graphs (replace with explicit principal checks).
6. Upgrade/proxy lifecycle assumptions.
