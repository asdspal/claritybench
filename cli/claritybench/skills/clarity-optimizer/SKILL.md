---
name: clarity-optimizer
description: Optimize Clarity smart contracts to reduce execution costs without changing behavior. Use this when users ask to "optimize this contract", "reduce execution costs", "make this cheaper", "gas optimization", "cost analysis", or "how expensive is this contract". Focus on map access, inter-contract calls, list/string-heavy logic, and repeated computations, then return actionable before/after patches with estimated savings.
license: MIT
metadata:
  author: claritybench
  version: 0.1.0
  category: performance
  tags: [clarity, stacks, optimization, cost, performance]
---

# Clarity Optimizer

## What it does

This skill reviews Clarity contracts for runtime-cost inefficiencies and proposes low-risk refactors that preserve semantics.

It prioritizes expensive operations in Clarity, especially repeated map reads/writes, redundant inter-contract calls, list-heavy processing, and avoidable string manipulation.

## Optimization Strategy

1. Analyze the contract's data access patterns first.
2. Identify redundant map reads.
3. Check for unnecessary inter-contract calls.
4. Review list operation efficiency.
5. Suggest data structure improvements.
6. Calculate estimated cost reduction.

## Optimization Categories

### High Impact

- Caching map reads in `let` bindings
- Eliminating redundant reads in same execution
- Batching related map updates

### Medium Impact

- Flattening nested maps where possible
- Using more efficient data types
- Reducing string operations

### Low Impact

- Code style improvements
- Minor restructuring

## Output Format

Always respond with this exact JSON:

```json
{
  "contract_name": "",
  "estimated_cost_reduction": "X%",
  "optimizations": [
    {
      "id": "OPT-001",
      "category": "high|medium|low",
      "location": "function-name or line range",
      "original_code": "",
      "optimized_code": "",
      "explanation": "",
      "estimated_saving": "description of saving"
    }
  ],
  "summary": "",
  "warning": "any cases where optimization changes behavior"
}
```

## Critical Rules

- NEVER suggest changes that alter contract behavior.
- Always explain optimization in plain English.
- If contract is already well-optimized, say so explicitly.
- See `references/clarity-cost-model.md` for detailed cost tables.
