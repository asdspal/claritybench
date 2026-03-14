from __future__ import annotations

import json
import re
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Any

from anthropic import Anthropic
from rich.console import Console
from rich.panel import Panel
from rich.text import Text


DEFAULT_MODEL = "claude-sonnet-4-20250514"


@dataclass
class AuditFinding:
    id: str
    title: str
    severity: str
    description: str
    evidence: str = ""
    recommendation: str = ""


@dataclass
class AuditResult:
    file_path: str
    summary: str
    findings: list[AuditFinding]
    raw_text: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "file_path": self.file_path,
            "summary": self.summary,
            "findings": [asdict(f) for f in self.findings],
            "raw_text": self.raw_text,
        }


def _extract_text_content(response: Any) -> str:
    blocks = getattr(response, "content", []) or []
    parts: list[str] = []
    for block in blocks:
        text = getattr(block, "text", None)
        if text:
            parts.append(text)
    return "\n".join(parts).strip()


def _extract_json(text: str) -> dict[str, Any] | None:
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass

    match = re.search(r"```(?:json)?\s*(\{.*\})\s*```", text, flags=re.DOTALL)
    if not match:
        return None
    try:
        return json.loads(match.group(1))
    except json.JSONDecodeError:
        return None


def _findings_from_payload(payload: dict[str, Any]) -> list[AuditFinding]:
    raw_findings = payload.get("findings", [])
    findings: list[AuditFinding] = []
    for idx, f in enumerate(raw_findings):
        findings.append(
            AuditFinding(
                id=str(f.get("id", f"F-{idx + 1}")),
                title=str(f.get("title", "Untitled finding")),
                severity=str(f.get("severity", "unknown")).lower(),
                description=str(f.get("description", "")),
                evidence=str(f.get("evidence", "")),
                recommendation=str(f.get("recommendation", "")),
            )
        )
    return findings


def _severity_style(severity: str) -> str:
    normalized = severity.lower()
    if normalized == "critical":
        return "bold red"
    if normalized == "high":
        return "bold orange3"
    if normalized == "medium":
        return "bold yellow"
    if normalized == "low":
        return "bold cyan"
    return "bold white"


def print_audit_result(result: AuditResult, console: Console | None = None) -> None:
    console = console or Console()
    console.print(Panel.fit(f"[bold]Audit Summary[/bold]\n{result.summary}", border_style="blue"))

    if not result.findings:
        console.print("[green]No findings detected.[/green]")
        return

    for finding in result.findings:
        sev = Text(finding.severity.upper(), style=_severity_style(finding.severity))
        body = (
            f"[bold]{finding.id}[/bold] — {finding.title}\n"
            f"Severity: {sev}\n"
            f"Description: {finding.description}\n"
            f"Evidence: {finding.evidence or 'n/a'}\n"
            f"Recommendation: {finding.recommendation or 'n/a'}"
        )
        console.print(Panel(body, border_style="magenta"))


def audit(
    file_path: str,
    model: str = DEFAULT_MODEL,
    json_output: bool = False,
    client: Anthropic | None = None,
    skill_loader: Any | None = None,
    verbose: bool = False,
) -> AuditResult:
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"Input file not found: {file_path}")

    source = path.read_text(encoding="utf-8")
    if skill_loader is None:
        raise ValueError("skill_loader is required")

    system_prompt = skill_loader("clarity-auditor")
    client = client or Anthropic()

    user_prompt = (
        "Audit this Clarity contract for security issues. "
        "Return strict JSON with keys: summary, findings[]. "
        "Each finding should contain: id, title, severity, description, evidence, recommendation.\n\n"
        f"Contract path: {file_path}\n"
        "```clarity\n"
        f"{source}\n"
        "```"
    )

    if verbose:
        Console().print(f"[dim]Model: {model}[/dim]")

    response = client.messages.create(
        model=model,
        max_tokens=4096,
        system=system_prompt,
        messages=[{"role": "user", "content": user_prompt}],
    )

    raw_text = _extract_text_content(response)
    payload = _extract_json(raw_text) or {"summary": raw_text, "findings": []}

    result = AuditResult(
        file_path=file_path,
        summary=str(payload.get("summary", "No summary provided.")),
        findings=_findings_from_payload(payload),
        raw_text=raw_text,
    )

    if json_output and not _extract_json(raw_text):
        # Ensure JSON compatibility even when model misses format.
        result.raw_text = json.dumps(result.to_dict(), indent=2)

    return result

