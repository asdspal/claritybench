# ClarityBench Benchmark Methodology

ClarityBench is an evaluation framework for measuring model performance on real Clarity smart contract security tasks.

Core benchmark artifacts live in:

- [`bench/vulnerabilities/`](../bench/vulnerabilities)
- [`bench/eval/run_bench.py`](../bench/eval/run_bench.py)
- [`bench/eval/scores/`](../bench/eval/scores)

---

## Dataset Overview

The benchmark currently includes **10 curated vulnerabilities**, each with:

- [`vulnerable.clar`](../bench/vulnerabilities/001-access-control/vulnerable.clar)
- [`patched.clar`](../bench/vulnerabilities/001-access-control/patched.clar)
- [`description.md`](../bench/vulnerabilities/001-access-control/description.md)
- [`metadata.json`](../bench/vulnerabilities/001-access-control/metadata.json)

### Sources

Cases are derived from:

- synthetic contracts designed to isolate vulnerability classes,
- patterns repeatedly observed in real smart-contract reviews,
- Clarity-specific security guidance and operational threat models.

### Coverage

Current coverage includes major Clarity vulnerability families:

- access control and authorization failures
- unchecked response values (`contract-call?`, transfer functions)
- principal confusion (`tx-sender` vs `contract-caller`)
- post-condition misuse assumptions
- oracle freshness/staleness handling
- trait-dispatch reentrancy patterns
- admin key / privilege integrity flaws

---

## Scoring Methodology

For each vulnerability case, the harness sends [`vulnerable.clar`](../bench/vulnerabilities/001-access-control/vulnerable.clar) to Claude with the `clarity-auditor` skill prompt and evaluates the returned findings.

### Recall

**Question:** What percentage of known vulnerabilities are detected?

Formula:

`recall = detected_cases / total_cases`

### Precision (estimate)

**Question:** Are flagged issues likely to be true positives?

ClarityBench reports a pragmatic estimate:

`precision_estimate = detected_cases / cases_with_any_finding`

This is an estimate (not a perfect precision proxy) because each benchmark case contains an intended primary vulnerability.

### Severity accuracy

**Question:** Did the model classify severity correctly?

Per-case score:

- `1` if expected severity appears in findings,
- `0` otherwise.

### Line accuracy

**Question:** Are reported locations near the true vulnerable lines?

Harness compares reported lines with expected vulnerable lines derived from `vulnerable` vs `patched` diffs, using tolerance windows.

---

## Running Evaluations

Run from repository root:

```bash
python bench/eval/run_bench.py
```

Optional model override:

```bash
python bench/eval/run_bench.py --model claude-opus-4-20250514
```

Custom output path:

```bash
python bench/eval/run_bench.py --output bench/eval/scores/custom_results.json
```

Verbose mode:

```bash
python bench/eval/run_bench.py --verbose
```

Outputs are written to timestamped JSON files under [`bench/eval/scores/`](../bench/eval/scores).

---

## Results Interpretation

### High recall, low severity accuracy

Model is spotting issues but may not assess risk correctly.

### High recall, low precision estimate

Model likely over-flags or produces noisy findings.

### Low recall, high precision estimate

Model is conservative and misses known vulnerabilities.

### Strong line accuracy

Model findings are not only correct but operationally useful for remediation.

---

## Comparison with EVMbench

ClarityBench parallels the EVMbench philosophy:

- fixed vulnerability corpus,
- standardized prompt/execution path,
- reproducible scoring,
- model-to-model comparability.

### Key differences for Clarity

ClarityBench adapts the methodology to Clarity’s unique properties:

- **Decidable language semantics** allow stronger static expectations.
- **Interpreted source-as-deployed model** prioritizes human-readable analysis.
- **Bitcoin-native / Stacks execution model** introduces principal and post-condition nuances absent from many EVM workflows.
- **No inheritance / different call semantics** shifts common vulnerability distributions.

---

## How to Cite

Use the following BibTeX entry:

```bibtex
@misc{claritybench2026,
  title        = {ClarityBench: An Evaluation Framework for AI Security Analysis of Clarity Smart Contracts},
  author       = {ClarityBench Contributors},
  year         = {2026},
  howpublished = {GitHub repository},
  note         = {Benchmark dataset, Claude skills, Python CLI, and TypeScript SDK for Stacks/Bitcoin smart contract evaluation}
}
```
