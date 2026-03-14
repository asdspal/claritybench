from __future__ import annotations

import json
import re
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Any

from anthropic import Anthropic
from rich.console import Console
from rich.panel import Panel


DEFAULT_MODEL = "claude-sonnet-4-20250514"


@dataclass
class OptimizationItem:
    id: str
    title: str
    impact: str
    before: str
    after: str
    rationale: str


@dataclass
class OptimizationResult:
    file_path: str
    summary: str
    optimizations: list[OptimizationItem]
    raw_text: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "file_path": self.file_path,
            "summary": self.summary,
            "optimizations": [asdict(x) for x in self.optimizations],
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


def _items_from_payload(payload: dict[str, Any]) -> list[OptimizationItem]:
    raw_items = payload.get("optimizations", [])
    items: list[OptimizationItem] = []
    for idx, item in enumerate(raw_items):
        items.append(
            OptimizationItem(
                id=str(item.get("id", f"O-{idx + 1}")),
                title=str(item.get("title", "Untitled optimization")),
                impact=str(item.get("impact", "unknown")),
                before=str(item.get("before", "")),
                after=str(item.get("after", "")),
                rationale=str(item.get("rationale", "")),
            )
        )
    return items


def print_optimization_result(result: OptimizationResult, console: Console | None = None) -> None:
    console = console or Console()
    console.print(Panel.fit(f"[bold]Optimization Summary[/bold]\n{result.summary}", border_style="cyan"))

    if not result.optimizations:
        console.print("[green]No optimizations suggested.[/green]")
        return

    for item in result.optimizations:
        body = (
            f"[bold]{item.id}[/bold] — {item.title}\n"
            f"Impact: [bold]{item.impact}[/bold]\n"
            f"[bold]Before[/bold]\n{item.before or 'n/a'}\n\n"
            f"[bold]After[/bold]\n{item.after or 'n/a'}\n\n"
            f"Rationale: {item.rationale or 'n/a'}"
        )
        console.print(Panel(body, border_style="green"))


def optimize(
    file_path: str,
    model: str = DEFAULT_MODEL,
    json_output: bool = False,
    client: Anthropic | None = None,
    skill_loader: Any | None = None,
    verbose: bool = False,
) -> OptimizationResult:
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"Input file not found: {file_path}")

    source = path.read_text(encoding="utf-8")
    if skill_loader is None:
        raise ValueError("skill_loader is required")

    system_prompt = skill_loader("clarity-optimizer")
    client = client or Anthropic()

    user_prompt = (
        "Optimize this Clarity contract for readability/cost/safety tradeoffs. "
        "Return strict JSON with keys: summary, optimizations[]. "
        "Each optimization should contain: id, title, impact, before, after, rationale.\n\n"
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
    payload = _extract_json(raw_text) or {"summary": raw_text, "optimizations": []}

    result = OptimizationResult(
        file_path=file_path,
        summary=str(payload.get("summary", "No summary provided.")),
        optimizations=_items_from_payload(payload),
        raw_text=raw_text,
    )

    if json_output and not _extract_json(raw_text):
        result.raw_text = json.dumps(result.to_dict(), indent=2)

    return result

