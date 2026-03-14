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
class TranslationResult:
    file_path: str
    summary: str
    translated_code: str
    notes: list[str]
    raw_text: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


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


def _extract_clarity_block(text: str) -> str:
    match = re.search(r"```(?:clarity|clar)\s*(.*?)\s*```", text, flags=re.DOTALL | re.IGNORECASE)
    return match.group(1).strip() if match else ""


def print_translation_result(result: TranslationResult, console: Console | None = None) -> None:
    console = console or Console()
    console.print(Panel.fit(f"[bold]Translation Summary[/bold]\n{result.summary}", border_style="blue"))

    if result.notes:
        console.print(Panel("\n".join(f"- {n}" for n in result.notes), title="Notes", border_style="magenta"))

    console.print(Panel(result.translated_code or "(no translated code)", title="Translated .clar", border_style="green"))


def translate(
    file_path: str,
    model: str = DEFAULT_MODEL,
    json_output: bool = False,
    client: Anthropic | None = None,
    skill_loader: Any | None = None,
    verbose: bool = False,
) -> TranslationResult:
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"Input file not found: {file_path}")

    source = path.read_text(encoding="utf-8")
    if skill_loader is None:
        raise ValueError("skill_loader is required")

    system_prompt = skill_loader("clarity-translator")
    client = client or Anthropic()

    user_prompt = (
        "Translate this Solidity contract into Clarity. "
        "Return strict JSON with keys: summary, translated_code, notes[].\n\n"
        f"Input path: {file_path}\n"
        "```solidity\n"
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
    payload = _extract_json(raw_text)

    if payload:
        translated_code = str(payload.get("translated_code", ""))
        notes = payload.get("notes", [])
        if not isinstance(notes, list):
            notes = [str(notes)]
        result = TranslationResult(
            file_path=file_path,
            summary=str(payload.get("summary", "No summary provided.")),
            translated_code=translated_code,
            notes=[str(n) for n in notes],
            raw_text=raw_text,
        )
    else:
        result = TranslationResult(
            file_path=file_path,
            summary="Model response was not strict JSON; extracted best-effort translation.",
            translated_code=_extract_clarity_block(raw_text),
            notes=["Raw model output preserved in raw_text."],
            raw_text=raw_text,
        )

    if json_output and not payload:
        result.raw_text = json.dumps(result.to_dict(), indent=2)

    return result

