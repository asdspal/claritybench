# Contributing to ClarityBench

ClarityBench welcomes contributions across dataset curation, skill quality, scoring methodology, CLI/SDK ergonomics, and documentation.

Use this guide when adding new benchmark vulnerabilities or Claude skills.

## Adding a New Vulnerability

### 1) Create the folder

Create a new directory under [`bench/vulnerabilities/`](../bench/vulnerabilities) using this format:

`0XX-vulnerability-name`

Example:

`bench/vulnerabilities/011-unchecked-burn/`

### 2) Add required files (exact names)

Each vulnerability entry must include all four files:

1. [`vulnerable.clar`](../bench/vulnerabilities/001-access-control/vulnerable.clar)
2. [`patched.clar`](../bench/vulnerabilities/001-access-control/patched.clar)
3. [`description.md`](../bench/vulnerabilities/001-access-control/description.md)
4. [`metadata.json`](../bench/vulnerabilities/001-access-control/metadata.json)

#### `metadata.json` minimum structure

```json
{
  "id": "011",
  "name": "unchecked-burn-path",
  "display_name": "Unchecked Burn Path",
  "type": "return-value",
  "severity": "high",
  "clarity_version": "2",
  "tags": ["token", "response-handling"],
  "affects": ["defi", "token"],
  "source": "synthetic",
  "date_added": "2026-03-14",
  "detection_hints": [
    "ft-burn? return value is not checked",
    "state update happens after unchecked burn"
  ]
}
```

#### `description.md` should include

- Summary
- Vulnerable code snippet
- Why dangerous in Clarity
- Fix snippet
- Detection guidance
- References

### 3) Quality bar

A contribution is accepted only if it is:

- **Realistic**: resembles real Stacks/Clarity audit findings.
- **Reproducible**: vulnerability and fix are deterministic and clear.
- **Actionable**: includes a concrete patch strategy, not only criticism.
- **Clarity-native**: leverages Clarity semantics (`tx-sender`, `contract-caller`, response types, post-conditions).

### 4) Severity guidelines

Use these conventions in [`metadata.json`](../bench/vulnerabilities/001-access-control/metadata.json):

- `critical`: direct protocol loss, irreversible authority takeover, or supply compromise.
- `high`: likely exploitable flaw with major fund or control impact.
- `medium`: meaningful security weakness with constrained blast radius.
- `low`: hard-to-exploit issue or limited-impact misconfiguration.

### 5) Test your vulnerability entry

Run the evaluation harness from [`bench/eval/run_bench.py`](../bench/eval/run_bench.py):

```bash
python bench/eval/run_bench.py --verbose
```

Check that:

- your new case is discovered,
- detection/severity/line metrics are produced,
- output JSON is written under [`bench/eval/scores/`](../bench/eval/scores).

### 6) Submit a PR

- Keep commits scoped (dataset entry + any docs updates).
- Explain threat model and why severity is correct.
- Include before/after snippets in the PR body.
- Link supporting references (audit writeups, docs, or security handbook sections).

---

## Adding a New Skill

### 1) Create folder (kebab-case)

Create a skill folder under [`skills/`](../skills):

`skills/your-skill-name/`

### 2) Required file

You must add:

- [`SKILL.md`](../skills/clarity-auditor/SKILL.md) (exact filename and case)

### 3) Optional files

- `references/` for deep material
- `examples/` for usage samples

### 4) SKILL.md format requirements

Follow the Claude Skills guide conventions used in [`repos/clarity-claude-plugin/skills/clarinet-cli/SKILL.md`](../../repos/clarity-claude-plugin/skills/clarinet-cli/SKILL.md):

- YAML frontmatter required with `---` delimiters
- include `name` and `description`
- `description` must explain both **what** the skill does and **when** to use it
- no XML tags
- keep concise operational tone
- progressive disclosure: core guidance in [`SKILL.md`](../skills/clarity-auditor/SKILL.md), depth in `references/`
- do **not** add `README.md` inside skill folders

### 5) Testing checklist

- frontmatter parses correctly
- skill can be loaded by CLI loader in [`cli/claritybench/main.py`](../cli/claritybench/main.py)
- prompt produces structured outputs expected by CLI/SDK functions
- no contradictions with Clarity semantics or security model

### 6) Submit

Include in PR:

- skill purpose
- expected input/output schema
- at least one concrete example in `examples/`
- rationale for why this skill belongs in ClarityBench

---

## Code of Conduct

Be respectful, precise, and security-focused.

- Assume good intent.
- Give technically grounded feedback.
- Avoid personal attacks, harassment, or exclusionary language.
- Keep discussions actionable and evidence-based.

By participating in this repository, you agree to uphold a professional and inclusive environment.
