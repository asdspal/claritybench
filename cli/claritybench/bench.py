from __future__ import annotations

import json
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Any

from anthropic import Anthropic
from rich.console import Console
from rich.table import Table

from .auditor import audit


DEFAULT_MODEL = "claude-sonnet-4-20250514"


@dataclass
class BenchCaseResult:
    id: str
    name: str
    detected: bool
    expected_type: str
    matched_finding: str


@dataclass
class BenchResult:
    target_file: str
    total_cases: int
    detected_cases: int
    recall_score: float
    cases: list[BenchCaseResult]

    def to_dict(self) -> dict[str, Any]:
        return {
            "target_file": self.target_file,
            "total_cases": self.total_cases,
            "detected_cases": self.detected_cases,
            "recall_score": self.recall_score,
            "cases": [asdict(c) for c in self.cases],
        }


def _is_detected(expected_type: str, findings: list[Any]) -> tuple[bool, str]:
    for finding in findings:
        joined = " ".join(
            [
                str(getattr(finding, "id", "")),
                str(getattr(finding, "title", "")),
                str(getattr(finding, "description", "")),
            ]
        ).lower()
        if expected_type.lower().replace("-", " ") in joined or expected_type.lower() in joined:
            return True, str(getattr(finding, "title", ""))
    return False, ""


def print_bench_result(result: BenchResult, console: Console | None = None) -> None:
    console = console or Console()

    table = Table(title="ClarityBench Vulnerability Recall")
    table.add_column("ID", style="bold")
    table.add_column("Vulnerability")
    table.add_column("Expected Type")
    table.add_column("Detected")
    table.add_column("Matched Finding")

    for case in result.cases:
        detected_text = "[green]yes[/green]" if case.detected else "[red]no[/red]"
        table.add_row(case.id, case.name, case.expected_type, detected_text, case.matched_finding or "-")

    console.print(table)
    console.print(
        f"[bold]Recall:[/bold] {result.detected_cases}/{result.total_cases} "
        f"= [cyan]{result.recall_score:.2%}[/cyan]"
    )


def bench(
    file_path: str,
    model: str = DEFAULT_MODEL,
    client: Anthropic | None = None,
    skill_loader: Any | None = None,
    verbose: bool = False,
) -> BenchResult:
    target_path = Path(file_path)
    if not target_path.exists():
        raise FileNotFoundError(f"Input file not found: {file_path}")

    if skill_loader is None:
        raise ValueError("skill_loader is required")

    base = Path(__file__).resolve().parents[2]
    vuln_root = base / "bench" / "vulnerabilities"
    case_dirs = sorted([p for p in vuln_root.iterdir() if p.is_dir()])

    client = client or Anthropic()
    results: list[BenchCaseResult] = []

    for case_dir in case_dirs:
        metadata_path = case_dir / "metadata.json"
        vulnerable_path = case_dir / "vulnerable.clar"

        if not metadata_path.exists() or not vulnerable_path.exists():
            continue

        metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
        case_id = str(metadata.get("id", case_dir.name.split("-")[0]))
        case_name = str(metadata.get("display_name", metadata.get("name", case_dir.name)))
        expected_type = str(metadata.get("type", "unknown"))

        audit_result = audit(
            file_path=str(vulnerable_path),
            model=model,
            json_output=True,
            client=client,
            skill_loader=skill_loader,
            verbose=verbose,
        )

        detected, matched = _is_detected(expected_type, audit_result.findings)
        results.append(
            BenchCaseResult(
                id=case_id,
                name=case_name,
                detected=detected,
                expected_type=expected_type,
                matched_finding=matched,
            )
        )

    total = len(results)
    detected_total = sum(1 for r in results if r.detected)
    recall = (detected_total / total) if total else 0.0

    return BenchResult(
        target_file=file_path,
        total_cases=total,
        detected_cases=detected_total,
        recall_score=recall,
        cases=results,
    )

