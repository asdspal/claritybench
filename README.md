# ClarityBench

**The first AI evaluation benchmark and Claude skills library for Clarity smart contracts — the Stacks answer to EVMbench**

[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
[![PyPI](https://img.shields.io/pypi/v/claritybench.svg)](https://pypi.org/project/claritybench/)
[![npm](https://img.shields.io/npm/v/claritybench.svg)](https://www.npmjs.com/package/claritybench)

ClarityBench is an AI evaluation framework for Clarity smart contracts on Stacks and Bitcoin L2 applications. It combines a curated vulnerability benchmark, Claude-ready skills, and developer tooling in Python and TypeScript.

## Why ClarityBench

OpenAI + Paradigm introduced EVMbench in February 2026 to evaluate AI performance on EVM security tasks. There is no equivalent benchmark focused on Clarity and Stacks.

Clarity is decidable and interpreted, which makes static analysis and deterministic reasoning first-class properties for AI-assisted workflows. This matters because Stacks contracts increasingly secure meaningful Bitcoin-backed value.

## What's Inside

| Component | Description |
|---|---|
| ClarityBench Dataset | 10 curated Clarity vulnerabilities with vulnerable + patched examples |
| Claude Skills | `clarity-auditor`, `clarity-optimizer`, `clarity-translator` |
| Python CLI | `pip install claritybench` — audit/optimize/translate from terminal |
| Node.js SDK | `npm install claritybench` — programmatic API for all three skills |

## Quick Start — 3 ways to use

### 1) Copy-paste a skill into Claude

Open [`skills/clarity-auditor/SKILL.md`](skills/clarity-auditor/SKILL.md) and copy its contents into your Claude skill/system-instructions workflow.

### 2) Python CLI

```bash
pip install claritybench
export ANTHROPIC_API_KEY=your_key
claritybench audit mycontract.clar
claritybench optimize mycontract.clar
claritybench translate mycontract.sol
claritybench bench mycontract.clar
```

### 3) Node.js SDK

```ts
import { audit } from 'claritybench';

async function main() {
  const result = audit('contracts/mycontract.clar');
  console.log(result.tool);
  console.log(result.status);
  console.log(result.target);
  console.log(result.message);
}

main();
```

## ClarityBench Vulnerability Dataset

| ID | Name | Type | Severity |
|---|---|---|---|
| 001 | Access control bypass in privileged setter | Access Control | High |
| 002 | Unchecked response from token transfer | Response Handling | High |
| 003 | Principal confusion with `tx-sender` | Authorization Model | High |
| 004 | Internal logic assumes post-condition enforcement | Post-Condition Misuse | Medium |
| 005 | Unauthorized mint path | Token Authorization | Critical |
| 006 | Oracle freshness not enforced | Oracle Integrity | High |
| 007 | Unchecked `stx-transfer?` result | STX Transfer Handling | High |
| 008 | Authorization map principal mismatch | Map Authorization | High |
| 009 | Trait callback sequencing risk | Trait Interaction | Medium |
| 010 | Admin key exposure and unsafe rotation | Admin Key Management | Critical |

## Roadmap

### v0.1 (current)

- 10 vulnerability benchmark dataset
- 3 Claude skills
- Python CLI + Node.js SDK

### v0.2 (post-grant)

- `clarity-generator` (English → Clarity)
- `clarity-tester` (auto unit tests)
- `clarity-documenter`
- `clarity-debugger`
- Expanded benchmark to 25+ vulnerabilities

### v0.3

- `clarity-tutor`
- `sbtc-advisor`
- Community-contributed skills
- CI/CD integration
- Public leaderboard

## Contributing

See [`docs/contributing.md`](docs/contributing.md).

## License

MIT
