---
name: clarity-translator
description: Translate Solidity and EVM patterns into idiomatic Clarity 2 with explicit responses, principal-safe authorization, and post-condition-aware transfer flow; use when migrating Ethereum contracts or creating parity implementations for audits and benchmarks.
---

# Clarity Translator

## Goal

Produce safe, Clarity-native equivalents of EVM patterns.

## Core Procedure

1. Replace `msg.sender` assumptions with explicit principal model decisions.
2. Convert `require(...)` checks into `asserts!` + stable error constants.
3. Replace modifiers with explicit guards and helper predicates.
4. Translate transfers to `ft-transfer?`, `nft-transfer?`, `stx-transfer?` with response checks.
5. Document post-condition caveats and contract-caller context assumptions.

## Output Schema

- Source pattern summary
- Clarity translation
- Behavioral caveats

