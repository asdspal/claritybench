# Worked Example: ERC-20 Solidity → SIP-010 Clarity

## Input (Solidity, ~25 lines)

```solidity
// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

contract MiniToken {
    string public name = "Mini Token";
    string public symbol = "MINI";
    uint8 public decimals = 6;
    uint256 public totalSupply;
    address public owner;
    mapping(address => uint256) public balanceOf;

    event Transfer(address indexed from, address indexed to, uint256 amount);

    constructor() {
        owner = msg.sender;
    }

    function mint(address to, uint256 amount) external {
        require(msg.sender == owner, "not owner");
        totalSupply += amount;
        balanceOf[to] += amount;
        emit Transfer(address(0), to, amount);
    }

    function transfer(address to, uint256 amount) external returns (bool) {
        require(balanceOf[msg.sender] >= amount, "insufficient");
        balanceOf[msg.sender] -= amount;
        balanceOf[to] += amount;
        emit Transfer(msg.sender, to, amount);
        return true;
    }
}
```

## Output (Required JSON)

```json
{
  "clarity_contract": ";; SIP-010-style translation of MiniToken\n(define-constant contract-owner tx-sender)\n(define-constant ERR-NOT-OWNER (err u100))\n(define-constant ERR-INSUFFICIENT-BALANCE (err u101))\n(define-constant ERR-BAD-AMOUNT (err u102))\n\n(define-fungible-token mini-token)\n\n(define-read-only (get-name)\n  (ok \"Mini Token\"))\n\n(define-read-only (get-symbol)\n  (ok \"MINI\"))\n\n(define-read-only (get-decimals)\n  (ok u6))\n\n(define-read-only (get-total-supply)\n  (ok (ft-get-supply mini-token)))\n\n(define-read-only (get-balance (who principal))\n  (ok (ft-get-balance mini-token who)))\n\n(define-public (mint (to principal) (amount uint))\n  (begin\n    (asserts! (is-eq tx-sender contract-owner) ERR-NOT-OWNER)\n    (asserts! (> amount u0) ERR-BAD-AMOUNT)\n    (try! (ft-mint? mini-token amount to))\n    (print {event: \"transfer\", from: none, to: to, amount: amount})\n    (ok true)))\n\n(define-public (transfer (amount uint) (sender principal) (recipient principal) (memo (optional (buff 34))))\n  (begin\n    (asserts! (> amount u0) ERR-BAD-AMOUNT)\n    (asserts! (is-eq tx-sender sender) ERR-NOT-OWNER)\n    (asserts! (>= (ft-get-balance mini-token sender) amount) ERR-INSUFFICIENT-BALANCE)\n    (try! (ft-transfer? mini-token amount sender recipient))\n    (match memo m (print m) 0x)\n    (print {event: \"transfer\", from: sender, to: recipient, amount: amount})\n    (ok true)))",
  "translation_notes": [
    {
      "solidity_pattern": "msg.sender owner check",
      "clarity_equivalent": "(asserts! (is-eq tx-sender contract-owner) ERR-NOT-OWNER)",
      "explanation": "Owner authorization is explicit at function entry; tx-sender is used for original caller semantics."
    },
    {
      "solidity_pattern": "mapping(address => uint256) balanceOf",
      "clarity_equivalent": "define-fungible-token + (ft-get-balance)",
      "explanation": "SIP-010 behavior uses native FT primitives instead of a manual balance map."
    },
    {
      "solidity_pattern": "totalSupply state variable",
      "clarity_equivalent": "(ft-get-supply mini-token)",
      "explanation": "Supply is derived from token primitive state; no parallel variable needed."
    },
    {
      "solidity_pattern": "event Transfer(...)",
      "clarity_equivalent": "(print {event: \"transfer\", ...})",
      "explanation": "Clarity uses print tuples for event-like observability."
    },
    {
      "solidity_pattern": "returns (bool) true on transfer",
      "clarity_equivalent": "(ok true)",
      "explanation": "Clarity public functions return response types; success path is explicit."
    }
  ],
  "limitations": [
    "No EVM log indexing equivalent; consumers must parse printed tuples.",
    "Gas and fee behavior differs from EVM; Clarinet cost checks are required during testing."
  ],
  "manual_review_required": [
    {
      "item": "transfer authorization uses tx-sender == sender",
      "reason": "May differ from expected delegated transfer behavior in some ERC-20 implementations.",
      "suggestion": "If allowances are needed, add SIP-010-compatible allowance/transfer-from flow."
    },
    {
      "item": "mint authority model",
      "reason": "Single-owner minting may be too centralized for production governance.",
      "suggestion": "Replace with multisig/governance principal checks and rotation procedures."
    }
  ],
  "sip_standards_used": [
    "SIP-010"
  ]
}
```

## Why manual review is still required

- Even simple ERC-20 translations can hide policy assumptions (allowances, mint governance, pause/blacklist behavior).
- The migration must validate principal model choices (`tx-sender` vs `contract-caller`) against expected integrations.
