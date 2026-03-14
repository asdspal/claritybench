---
name: clarity-optimizer
description: Optimize Clarity 2 contracts for lower runtime/cost and clearer control flow without changing behavior; use when preparing contracts for production, reducing fee overhead, or refactoring repeated logic safely.
---

# Clarity Optimizer

## Goal

Reduce interpreted execution cost while preserving semantics.

## Core Procedure

1. Remove duplicate map lookups and repeated expression evaluation.
2. Replace nested branching with guard-style `asserts!` where applicable.
3. Minimize unnecessary external calls.
4. Consolidate constants and reusable predicates.
5. Validate unchanged return signatures and state transitions.

## Output Schema

- Before snippet
- After snippet
- Cost rationale
- Equivalence notes

