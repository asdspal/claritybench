# ClarityBench Vulnerability Dataset

The benchmark corpus is located in `bench/vulnerabilities/`.

Each case contains:

- `vulnerable.clar`
- `patched.clar`
- `description.md`
- `metadata.json`

The runner in `bench/eval/run_bench.py` scans all case metadata and writes a summary JSON to `bench/eval/scores/latest.json`.

