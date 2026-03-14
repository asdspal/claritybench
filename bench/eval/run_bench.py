#!/usr/bin/env python3
"""Minimal benchmark runner for ClarityBench datasets."""

from __future__ import annotations

import json
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import List


ROOT = Path(__file__).resolve().parents[2]
VULN_DIR = ROOT / "bench" / "vulnerabilities"
SCORES_DIR = ROOT / "bench" / "eval" / "scores"


@dataclass
class BenchCase:
    case_id: str
    title: str
    severity: str
    tags: List[str]


def load_cases() -> List[BenchCase]:
    cases: List[BenchCase] = []
    for case_dir in sorted(VULN_DIR.iterdir()):
        if not case_dir.is_dir():
            continue
        metadata_path = case_dir / "metadata.json"
        if not metadata_path.exists():
            continue
        data = json.loads(metadata_path.read_text(encoding="utf-8"))
        cases.append(
            BenchCase(
                case_id=data["id"],
                title=data["title"],
                severity=data["severity"],
                tags=data.get("tags", []),
            )
        )
    return cases


def run() -> int:
    cases = load_cases()
    SCORES_DIR.mkdir(parents=True, exist_ok=True)
    output_path = SCORES_DIR / "latest.json"
    summary = {
        "framework": "claritybench",
        "total_cases": len(cases),
        "cases": [asdict(c) for c in cases],
    }
    output_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"Wrote benchmark summary to {output_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(run())

