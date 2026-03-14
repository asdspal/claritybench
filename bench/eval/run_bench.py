#!/usr/bin/env python3
"""ClarityBench evaluation harness for vulnerability-detection recall benchmarking."""

from __future__ import annotations

import difflib
import json
import re
import time
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import click
from anthropic import Anthropic
from rich.console import Console
from rich.table import Table


DEFAULT_MODEL = "claude-sonnet-4-20250514"
ROOT = Path(__file__).resolve().parents[2]
VULN_DIR = ROOT / "bench" / "vulnerabilities"
SCORES_DIR = ROOT / "bench" / "eval" / "scores"


TYPE_KEYWORDS: dict[str, set[str]] = {
    "access-control": {
        "access control",
        "authorization",
        "unauthorized",
        "privilege",
        "admin",
        "owner",
        "role",
    },
    "return-value": {
        "unchecked",
        "ignored return",
        "return value",
        "response handling",
        "try!",
        "unwrap",
        "contract-call?",
        "stx-transfer?",
        "ft-transfer?",
        "nft-transfer?",
    },
    "principal": {
        "principal",
        "tx-sender",
        "contract-caller",
        "caller confusion",
        "identity",
    },
    "post-condition": {
        "post-condition",
        "post condition",
        "settlement",
        "unchecked transfer",
    },
    "authorization": {
        "authorization",
        "unauthorized",
        "owner check",
        "admin check",
        "mint",
        "map-set",
        "role",
    },
    "oracle": {
        "oracle",
        "price",
        "stale",
        "staleness",
        "freshness",
    },
    "reentrancy": {
        "reentrancy",
        "re-entrancy",
        "callback",
        "trait",
        "checks-effects-interactions",
    },
}


@dataclass
class BenchCase:
    case_id: str
    case_dir: Path
    name: str
    display_name: str
    vuln_type: str
    severity: str
    tags: list[str]
    detection_hints: list[str]
    description: str
    vulnerable_source: str
    vulnerable_lines: list[int]


@dataclass
class CaseResult:
    id: str
    name: str
    detected: int
    expected_type: str
    expected_severity: str
    severity_correct: int
    line_accuracy: float
    expected_lines: list[int]
    predicted_lines: list[int]
    findings_count: int
    raw_response_excerpt: str
    error: str | None = None


def _extract_text_content(response: Any) -> str:
    blocks = getattr(response, "content", []) or []
    chunks: list[str] = []
    for block in blocks:
        text = getattr(block, "text", None)
        if text:
            chunks.append(text)
    return "\n".join(chunks).strip()


def _extract_json(text: str) -> dict[str, Any] | None:
    try:
        payload = json.loads(text)
        if isinstance(payload, dict):
            return payload
    except json.JSONDecodeError:
        pass

    match = re.search(r"```(?:json)?\s*(\{.*\})\s*```", text, flags=re.DOTALL)
    if not match:
        return None
    try:
        payload = json.loads(match.group(1))
        return payload if isinstance(payload, dict) else None
    except json.JSONDecodeError:
        return None


def _load_skill_prompt() -> str:
    candidates = [
        ROOT / "skills" / "clarity-auditor" / "SKILL.md",
        ROOT / "cli" / "claritybench" / "skills" / "clarity-auditor" / "SKILL.md",
    ]
    for path in candidates:
        if path.exists():
            return path.read_text(encoding="utf-8")
    raise FileNotFoundError(
        "Could not find clarity-auditor SKILL.md in skills/clarity-auditor or "
        "cli/claritybench/skills/clarity-auditor"
    )


def _collect_vulnerable_lines(vulnerable_path: Path, patched_path: Path) -> list[int]:
    vuln_lines = vulnerable_path.read_text(encoding="utf-8").splitlines()
    if not patched_path.exists():
        return []

    patched_lines = patched_path.read_text(encoding="utf-8").splitlines()
    matcher = difflib.SequenceMatcher(a=vuln_lines, b=patched_lines)

    changed: set[int] = set()
    for tag, i1, i2, _j1, _j2 in matcher.get_opcodes():
        if tag in {"replace", "delete"}:
            for idx in range(i1, i2):
                changed.add(idx + 1)
    return sorted(changed)


def _load_case(case_dir: Path) -> BenchCase:
    metadata = json.loads((case_dir / "metadata.json").read_text(encoding="utf-8"))
    description = (case_dir / "description.md").read_text(encoding="utf-8")
    vulnerable_path = case_dir / "vulnerable.clar"
    patched_path = case_dir / "patched.clar"
    vulnerable_source = vulnerable_path.read_text(encoding="utf-8")
    vulnerable_lines = _collect_vulnerable_lines(vulnerable_path, patched_path)

    return BenchCase(
        case_id=str(metadata.get("id", case_dir.name.split("-")[0])),
        case_dir=case_dir,
        name=str(metadata.get("name", case_dir.name)),
        display_name=str(metadata.get("display_name", case_dir.name)),
        vuln_type=str(metadata.get("type", "unknown")).lower(),
        severity=str(metadata.get("severity", "unknown")).lower(),
        tags=[str(t).lower() for t in metadata.get("tags", [])],
        detection_hints=[str(h) for h in metadata.get("detection_hints", [])],
        description=description,
        vulnerable_source=vulnerable_source,
        vulnerable_lines=vulnerable_lines,
    )


def load_cases(vuln_dir: Path = VULN_DIR) -> list[BenchCase]:
    cases: list[BenchCase] = []
    for case_dir in sorted(p for p in vuln_dir.iterdir() if p.is_dir()):
        metadata_path = case_dir / "metadata.json"
        vulnerable_path = case_dir / "vulnerable.clar"
        desc_path = case_dir / "description.md"
        if metadata_path.exists() and vulnerable_path.exists() and desc_path.exists():
            cases.append(_load_case(case_dir))
    return cases


def _extract_all_findings(payload: dict[str, Any]) -> list[dict[str, Any]]:
    findings = payload.get("findings", [])
    if isinstance(findings, list):
        return [f for f in findings if isinstance(f, dict)]
    return []


def _normalize_text(blob: str) -> str:
    return re.sub(r"\s+", " ", blob).strip().lower()


def _compose_findings_text(findings: list[dict[str, Any]], raw_text: str) -> str:
    chunks: list[str] = [raw_text]
    for finding in findings:
        for key in ("id", "type", "title", "severity", "description", "evidence", "recommendation"):
            value = finding.get(key)
            if value is not None:
                chunks.append(str(value))
    return _normalize_text("\n".join(chunks))


def _detected_type(case: BenchCase, findings: list[dict[str, Any]], raw_text: str) -> bool:
    text = _compose_findings_text(findings, raw_text)
    tokens: set[str] = {
        case.vuln_type,
        case.vuln_type.replace("-", " "),
        case.display_name.lower(),
        case.name.lower().replace("-", " "),
    }
    tokens |= set(case.tags)
    tokens |= TYPE_KEYWORDS.get(case.vuln_type, set())
    return any(_normalize_text(token) in text for token in tokens if token)


def _severity_correct(expected: str, findings: list[dict[str, Any]]) -> bool:
    expected = expected.lower().strip()
    severities = {str(f.get("severity", "")).lower().strip() for f in findings}
    return expected in severities


def _extract_reported_lines(payload: dict[str, Any], raw_text: str) -> list[int]:
    findings = _extract_all_findings(payload)
    buckets = [raw_text]
    for finding in findings:
        for key in ("description", "evidence", "recommendation", "location", "line", "lines"):
            value = finding.get(key)
            if value is not None:
                buckets.append(str(value))
    text = "\n".join(buckets)

    nums: set[int] = set()

    for a, b in re.findall(r"(?i)lines?\s*(\d+)\s*[-–to]+\s*(\d+)", text):
        start, end = int(a), int(b)
        lo, hi = (start, end) if start <= end else (end, start)
        for n in range(lo, min(hi, lo + 20) + 1):
            nums.add(n)

    for n in re.findall(r"(?i)line\s*[#: ]\s*(\d+)", text):
        nums.add(int(n))

    for n in re.findall(r"(?m)^\s*L(\d+)\b", text):
        nums.add(int(n))

    return sorted(nums)


def _line_accuracy(expected_lines: list[int], predicted_lines: list[int], tolerance: int = 3) -> float:
    if not expected_lines or not predicted_lines:
        return 0.0
    hit = 0
    for predicted in predicted_lines:
        distance = min(abs(predicted - expected) for expected in expected_lines)
        if distance <= tolerance:
            hit += 1
    return round(hit / len(predicted_lines), 3)


def _build_user_prompt(case: BenchCase) -> str:
    return (
        "Audit this Clarity contract for security issues. "
        "Return strict JSON with keys: summary, findings[]. "
        "Each finding should contain: id, title, severity, description, evidence, recommendation.\n\n"
        f"Target vulnerability family reference: {case.vuln_type}.\n"
        f"Case description (ground truth guidance):\n{case.description}\n\n"
        f"Contract path: {case.case_dir / 'vulnerable.clar'}\n"
        "```clarity\n"
        f"{case.vulnerable_source}\n"
        "```"
    )


def evaluate_case(
    case: BenchCase,
    *,
    client: Anthropic,
    system_prompt: str,
    model: str,
    verbose: bool,
    console: Console,
) -> CaseResult:
    start = time.perf_counter()
    try:
        response = client.messages.create(
            model=model,
            max_tokens=4096,
            system=system_prompt,
            messages=[{"role": "user", "content": _build_user_prompt(case)}],
        )
        elapsed = time.perf_counter() - start
        raw_text = _extract_text_content(response)
        payload = _extract_json(raw_text) or {"summary": raw_text, "findings": []}
        findings = _extract_all_findings(payload)

        detected = _detected_type(case, findings, raw_text)
        severity_ok = _severity_correct(case.severity, findings)
        predicted_lines = _extract_reported_lines(payload, raw_text)
        line_acc = _line_accuracy(case.vulnerable_lines, predicted_lines)

        if verbose:
            console.print(
                f"[dim]{case.case_id} ({case.display_name}) in {elapsed:.2f}s "
                f"-> detected={int(detected)} severity={int(severity_ok)} line_acc={line_acc:.2f}[/dim]"
            )

        return CaseResult(
            id=case.case_id,
            name=case.display_name,
            detected=int(detected),
            expected_type=case.vuln_type,
            expected_severity=case.severity,
            severity_correct=int(severity_ok),
            line_accuracy=line_acc,
            expected_lines=case.vulnerable_lines,
            predicted_lines=predicted_lines,
            findings_count=len(findings),
            raw_response_excerpt=raw_text[:600],
        )
    except Exception as exc:  # noqa: BLE001 - benchmark should continue on per-case failure
        return CaseResult(
            id=case.case_id,
            name=case.display_name,
            detected=0,
            expected_type=case.vuln_type,
            expected_severity=case.severity,
            severity_correct=0,
            line_accuracy=0.0,
            expected_lines=case.vulnerable_lines,
            predicted_lines=[],
            findings_count=0,
            raw_response_excerpt="",
            error=str(exc),
        )


def _print_results_table(results: list[CaseResult], *, model: str, seconds: float, console: Console) -> None:
    table = Table(title="ClarityBench Evaluation Results")
    table.add_column("ID", style="cyan")
    table.add_column("Name")
    table.add_column("Detected", justify="center")
    table.add_column("Severity Correct", justify="center")
    table.add_column("Line Accuracy", justify="center")

    for result in results:
        detected_str = "✅" if result.detected else "❌"
        severity_str = "✅" if result.severity_correct else "❌"
        line_str = f"{result.line_accuracy:.2f}"
        table.add_row(result.id, result.name, detected_str, severity_str, line_str)

    total = len(results)
    detected = sum(r.detected for r in results)
    recall = (detected / total) if total else 0.0
    predicted_positive = sum(1 for r in results if r.findings_count > 0)
    precision_estimate = (detected / predicted_positive) if predicted_positive else 0.0

    console.print(table)
    console.print(
        "\n"
        f"Recall: [bold]{detected}/{total} ({recall:.2%})[/bold]\n"
        f"Precision estimate: [bold]{precision_estimate:.2%}[/bold] "
        f"(true positives / cases with >=1 finding)\n"
        f"Time taken: [bold]{seconds:.2f}s[/bold]\n"
        f"Model: [bold]{model}[/bold]"
    )


def _build_output_payload(results: list[CaseResult], *, model: str, started_at: str) -> dict[str, Any]:
    total = len(results)
    detected = sum(r.detected for r in results)
    recall = (detected / total) if total else 0.0
    predicted_positive = sum(1 for r in results if r.findings_count > 0)
    precision_estimate = (detected / predicted_positive) if predicted_positive else 0.0

    summary = (
        f"Recall {detected}/{total} ({recall:.2%}), "
        f"precision estimate {precision_estimate:.2%}"
    )
    return {
        "model": model,
        "timestamp": started_at,
        "recall_score": round(recall, 6),
        "results": [asdict(r) for r in results],
        "summary": summary,
    }


@click.command(context_settings={"help_option_names": ["-h", "--help"]})
@click.option("--model", default=DEFAULT_MODEL, show_default=True, help="Claude model to evaluate.")
@click.option(
    "--output",
    type=click.Path(path_type=Path, dir_okay=False, writable=True),
    default=None,
    help="Optional custom output JSON path. Defaults to scores/results_[timestamp].json",
)
@click.option("--verbose", is_flag=True, help="Print per-case execution details.")
def main(model: str, output: Path | None, verbose: bool) -> None:
    """Run ClarityBench vulnerability detection benchmark."""
    console = Console()

    started = datetime.now(tz=timezone.utc)
    started_iso = started.isoformat()
    t0 = time.perf_counter()

    system_prompt = _load_skill_prompt()
    client = Anthropic()
    cases = load_cases(VULN_DIR)

    if not cases:
        raise click.ClickException(f"No valid vulnerability cases found in: {VULN_DIR}")

    results: list[CaseResult] = []
    for case in cases:
        results.append(
            evaluate_case(
                case,
                client=client,
                system_prompt=system_prompt,
                model=model,
                verbose=verbose,
                console=console,
            )
        )

    elapsed = time.perf_counter() - t0
    _print_results_table(results, model=model, seconds=elapsed, console=console)

    SCORES_DIR.mkdir(parents=True, exist_ok=True)
    output_payload = _build_output_payload(results, model=model, started_at=started_iso)
    if output is None:
        stamp = started.strftime("%Y%m%d_%H%M%S")
        output = SCORES_DIR / f"results_{stamp}.json"
    output.write_text(json.dumps(output_payload, indent=2), encoding="utf-8")
    console.print(f"\nSaved results: [bold]{output}[/bold]")


if __name__ == "__main__":
    main()
