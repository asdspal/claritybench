---
name: clarity-translator
description: Translate Solidity/EVM contracts into idiomatic Clarity for Stacks. Use when users ask to "convert this Solidity to Clarity", "translate this contract", "migrate from Ethereum to Stacks", "Solidity to Clarity", "port this EVM contract", or "rewrite in Clarity". Preserves behavior, flags non-equivalent patterns, and outputs complete runnable Clarity with structured migration notes.
license: MIT
metadata:
  author: claritybench
  version: 0.1.0
  category: development
  tags: [clarity, stacks, solidity, translation, migration, ethereum]
---

# Clarity Translator

For EVM developers migrating to Stacks, this skill converts Solidity contracts into secure, Clarity-native implementations while preserving contract intent.

## Translation Approach

1. Analyze the Solidity contract's intent and functionality first.
2. Map each Solidity pattern to its Clarity equivalent.
3. Identify patterns with NO direct equivalent (flag for manual review).
4. Produce idiomatic Clarity — not literal translation.
5. Add translation notes explaining every non-obvious decision.

## Key Translation Rules

| Solidity | Clarity equivalent | Notes |
|---|---|---|
| `msg.sender` | `tx-sender` (original caller) or `contract-caller` (immediate caller) | Pick explicitly based on trust boundary. |
| `require(x, "msg")` | `(asserts! x (err u100))` | Prefer named error constants for production contracts. |
| `revert()` | `(err uXXX)` | Use explicit, stable error codes. |
| `constructor` | None — use initialization patterns | Use deploy-time vars/constants and init guards when needed. |
| `mapping(k => v)` | `(define-map map-name {key-type} {value-type})` | Use tuple keys/values for structured state. |
| `event Emit()` | `(print {event: "name", data: value})` | Emit structured event tuples. |
| `modifier` | Inline checks or private functions | Use `asserts!` and helper guard functions. |
| `inheritance` | Traits (interfaces only, no implementation inheritance) | Flatten logic manually. |
| `for` loop | `fold` or `map` on lists (no dynamic loops) | Clarity forbids unbounded dynamic iteration. |
| `uint256` | `uint` | |
| `int256` | `int` | |
| `address` | `principal` | |
| ERC-20 | SIP-010 fungible token standard | |
| ERC-721 | SIP-009 NFT standard | |
| `payable` | Handled via `stx-transfer?` explicitly | Always check transfer responses. |
| `view`/`pure` | `define-read-only` | |
| `external`/`public` | `define-public` | |
| `internal`/`private` | `define-private` | |

## Patterns That Need Manual Review

Always flag these for human review:

- Complex inheritance hierarchies → must be flattened
- Dynamic loops → must be converted to `fold`/`map` on bounded lists
- Assembly/yul code → no equivalent, must redesign
- Cross-contract calls with callbacks → reentrancy patterns differ
- Upgradeable proxy patterns → Clarity contracts are immutable
- Complex access control with roles → simplify to principal checks

## Output Schema

Always respond with:

```json
{
  "clarity_contract": "full contract code here",
  "translation_notes": [
    {
      "solidity_pattern": "",
      "clarity_equivalent": "",
      "explanation": ""
    }
  ],
  "limitations": [],
  "manual_review_required": [
    {
      "item": "",
      "reason": "",
      "suggestion": ""
    }
  ],
  "sip_standards_used": []
}
```

## Critical Rules

- Always produce complete, runnable Clarity code
- Never silently drop functionality — flag everything that needs manual review
- Use SIP-010 for ERC-20 and SIP-009 for ERC-721
- See `references/solidity-to-clarity-patterns.md` for detailed examples
