# ClarityBench Evaluation Harness

This directory contains the benchmark runner for evaluating Claude on known Clarity vulnerabilities.

The primary entrypoint is [`run_bench.py`](run_bench.py), which evaluates all vulnerability cases under [`../vulnerabilities/`](../vulnerabilities).

## Prerequisites

- Python 3.10+
- Anthropic API key set in environment:

```bash
export ANTHROPIC_API_KEY="your_key_here"
```

- Python dependencies:

```bash
pip install "anthropic>=0.40.0" "rich>=13.0.0" "click>=8.0.0"
```

## Running the benchmark

From this directory:

```bash
python run_bench.py
```

Run against a different model:

```bash
python run_bench.py --model claude-opus-4-20250514
```

Write to a custom output file:

```bash
python run_bench.py --output custom_results.json
```

Enable per-case logs:

```bash
python run_bench.py --verbose
```

## Interpreting results

The harness prints a Rich table per vulnerability:

- `name`
- `detected`
- `severity_correct`
- `line_accuracy`

It also prints aggregate metrics:

- **Recall**: `detected_cases / total_cases`
- **Precision estimate**: `detected_cases / cases_with_any_findings`
- **Time taken**
- **Model used**

> Precision is an estimate because this benchmark has one intended vulnerability per case and uses type matching heuristics over model findings.

## How scoring works

For each case in [`../vulnerabilities/`](../vulnerabilities):

1. Load [`metadata.json`](../vulnerabilities/001-access-control/metadata.json)
2. Load [`description.md`](../vulnerabilities/001-access-control/description.md)
3. Load [`vulnerable.clar`](../vulnerabilities/001-access-control/vulnerable.clar)
4. Send the contract to Claude using the `clarity-auditor` skill as system prompt
5. Parse model JSON response (`summary`, `findings[]`)
6. Score:
   - `detected`: `1` if expected vulnerability type is found, else `0`
   - `severity_correct`: `1` if expected severity appears in findings, else `0`
   - `line_accuracy`: overlap score between expected vulnerable lines and reported lines (with tolerance)

Results are saved to [`scores/`](scores/) as:

- `scores/results_[timestamp].json` (default)
- or custom path from `--output`

Output JSON format:

```json
{
  "model": "...",
  "timestamp": "...",
  "recall_score": 0.0,
  "results": [],
  "summary": "..."
}
```

## Adding new vulnerabilities

Add a new directory under [`../vulnerabilities/`](../vulnerabilities) with:

- `metadata.json`
- `description.md`
- `vulnerable.clar`
- `patched.clar`

Recommended metadata fields:

- `id`
- `name`
- `display_name`
- `type`
- `severity`
- `tags`
- `detection_hints`

`run_bench.py` auto-discovers any case directory containing the required files.

