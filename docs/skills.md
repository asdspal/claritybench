# Using ClarityBench Skills

ClarityBench provides three Claude skills:

- `clarity-auditor`
- `clarity-optimizer`
- `clarity-translator`

This guide covers four integration paths:

1. Claude.ai
2. Python CLI
3. Node.js SDK
4. Direct API

---

## Method 1: Claude.ai

### Step-by-step flow

1. Open Claude.ai and start a new chat.
2. Attach or paste your contract source.
3. Insert the matching skill prompt from [`skills/clarity-auditor/SKILL.md`](../skills/clarity-auditor/SKILL.md), [`skills/clarity-optimizer/SKILL.md`](../skills/clarity-optimizer/SKILL.md), or [`skills/clarity-translator/SKILL.md`](../skills/clarity-translator/SKILL.md).
4. Ask for strict structured output (JSON when needed).
5. Validate findings/optimizations/translations against contract intent.

### Screenshot descriptions (text-only)

- **Screenshot A (chat setup):** Claude message box with contract pasted and a short instruction: “Use clarity-auditor. Return JSON findings.”
- **Screenshot B (skill prompt pasted):** Frontmatter + core instructions from `SKILL.md` visible in chat context.
- **Screenshot C (result panel):** Model response containing severity, category, evidence lines, and recommendations.

---

## Method 2: Python CLI

The console entrypoint is [`claritybench=claritybench.main:cli`](../cli/setup.py), with command handlers in [`cli/claritybench/main.py`](../cli/claritybench/main.py).

### Prerequisites

```bash
export ANTHROPIC_API_KEY="your_key_here"
```

### Audit

```bash
claritybench audit contract.clar
claritybench audit contract.clar --model claude-sonnet-4-20250514 --json
claritybench audit contract.clar --output reports/audit.json --verbose
```

### Optimize

```bash
claritybench optimize contract.clar
claritybench optimize contract.clar --json --output reports/opt.json
```

### Translate

```bash
claritybench translate contract.sol
claritybench translate contract.sol --model claude-opus-4-20250514 --json
```

### Bench command (CLI-level benchmark helper)

```bash
claritybench bench contract.clar --verbose
```

### Full benchmark harness (dataset-wide)

```bash
python bench/eval/run_bench.py
python bench/eval/run_bench.py --model claude-opus-4-20250514 --verbose
```

---

## Method 3: Node.js / TypeScript SDK

Exports are defined in [`sdk/src/index.ts`](../sdk/src/index.ts): `audit`, `optimize`, `translate`.

### Install

```bash
npm install claritybench
```

### Audit example

```ts
import { audit } from 'claritybench';

const report = await audit(clarityCode, {
  apiKey: process.env.ANTHROPIC_API_KEY,
  model: 'claude-sonnet-4-20250514'
});

console.log(report.summary);
console.log(report.vulnerabilities);
```

### Optimize example

```ts
import { optimize } from 'claritybench';

const report = await optimize(clarityCode, {
  apiKey: process.env.ANTHROPIC_API_KEY
});

console.log(report.optimizedCode);
console.log(report.optimizations);
```

### Translate example

```ts
import { translate } from 'claritybench';

const report = await translate(solidityCode, {
  apiKey: process.env.ANTHROPIC_API_KEY
});

console.log(report.clarityCode);
console.log(report.notes);
```

See output interfaces in [`sdk/src/types.ts`](../sdk/src/types.ts).

---

## Method 4: Direct API

Load a skill prompt directly from disk and pass it as the Anthropic `system` prompt.

```python
from pathlib import Path
from anthropic import Anthropic

skill_prompt = Path("skills/clarity-auditor/SKILL.md").read_text(encoding="utf-8")
contract_code = Path("contract.clar").read_text(encoding="utf-8")

client = Anthropic()
resp = client.messages.create(
    model="claude-sonnet-4-20250514",
    max_tokens=4096,
    system=skill_prompt,
    messages=[
        {
            "role": "user",
            "content": (
                "Audit this Clarity contract for vulnerabilities. "
                "Return strict JSON.\n\n"
                f"```clarity\n{contract_code}\n```"
            ),
        }
    ],
)

print(resp)
```

---

## Skill Descriptions

### `clarity-auditor`

**What it does:** Security review of Clarity code for vulnerability classes such as access-control flaws, principal confusion, unchecked responses, oracle misuse, and trait/reentrancy hazards.

**Typical input:** Clarity contract source.

**Typical output:** Summary + structured vulnerability findings (severity, category, location/evidence, remediation).

**Use cases:**

- pre-deploy security review
- regression checks after refactors
- benchmark evaluation in [`bench/eval/run_bench.py`](../bench/eval/run_bench.py)

### `clarity-optimizer`

**What it does:** Suggests cost/performance improvements while preserving behavior and security assumptions.

**Typical input:** Clarity contract source.

**Typical output:** Optimized code candidates, rationale, tradeoffs, estimated impact.

**Use cases:**

- reducing runtime cost
- simplifying repeated state reads/writes
- improving maintainability for high-traffic contracts

### `clarity-translator`

**What it does:** Translates Solidity patterns into idiomatic Clarity 2 patterns.

**Typical input:** Solidity source.

**Typical output:** Clarity code, mapping notes, assumptions, and warnings where semantics differ.

**Use cases:**

- porting EVM contracts to Stacks
- documenting Solidity-to-Clarity conceptual mapping
- bootstrapping migration prototypes
