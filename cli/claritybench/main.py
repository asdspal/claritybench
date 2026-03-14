from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Callable, Optional

import click
from anthropic import Anthropic
from rich.console import Console

from . import __version__
from .auditor import audit, print_audit_result
from .bench import bench, print_bench_result
from .optimizer import optimize, print_optimization_result
from .translator import translate, print_translation_result


DEFAULT_MODEL = "claude-sonnet-4-20250514"
console = Console()


def _get_client() -> Anthropic:
    try:
        api_key = os.environ["ANTHROPIC_API_KEY"]
    except KeyError as exc:
        raise click.ClickException(
            "Missing ANTHROPIC_API_KEY environment variable. "
            "Export it before running claritybench commands."
        ) from exc
    return Anthropic(api_key=api_key)


def _load_skill(skill_name: str) -> str:
    # Preferred location for this repo structure:
    # claritybench/skills/<skill-name>/SKILL.md
    repo_root = Path(__file__).resolve().parents[2]
    candidates = [
        repo_root / "skills" / skill_name / "SKILL.md",
        Path(__file__).resolve().parent / "skills" / skill_name / "SKILL.md",
    ]

    for path in candidates:
        if path.exists():
            return path.read_text(encoding="utf-8")

    raise FileNotFoundError(f"Skill file not found for '{skill_name}'. Checked: {candidates}")


def _write_output(output_file: Optional[str], payload: dict) -> None:
    if not output_file:
        return
    out_path = Path(output_file)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")


def _common_options(func: Callable) -> Callable:
    func = click.option("--verbose", is_flag=True, default=False, help="Show API call details")(func)
    func = click.option("--model", default=DEFAULT_MODEL, show_default=True, help="Override Claude model")(func)
    func = click.option("--output", "output_file", default=None, help="Save output to file")(func)
    func = click.option("--json", "json_output", is_flag=True, default=False, help="Output raw JSON only")(func)
    return func


@click.group()
@click.version_option(version=__version__)
def cli() -> None:
    """ClarityBench CLI."""


@cli.command(name="audit")
@click.argument("file_path", type=click.Path(exists=True, dir_okay=False, path_type=Path))
@_common_options
def audit_cmd(file_path: Path, json_output: bool, output_file: str | None, model: str, verbose: bool) -> None:
    """Run clarity-auditor on a .clar contract."""
    try:
        result = audit(
            file_path=str(file_path),
            model=model,
            json_output=json_output,
            client=_get_client(),
            skill_loader=_load_skill,
            verbose=verbose,
        )
    except Exception as exc:
        raise click.ClickException(str(exc)) from exc

    payload = result.to_dict()

    if json_output:
        click.echo(json.dumps(payload, indent=2))
    else:
        print_audit_result(result, console=console)
        console.print_json(json.dumps(payload))

    _write_output(output_file, payload)


@cli.command(name="optimize")
@click.argument("file_path", type=click.Path(exists=True, dir_okay=False, path_type=Path))
@_common_options
def optimize_cmd(file_path: Path, json_output: bool, output_file: str | None, model: str, verbose: bool) -> None:
    """Run clarity-optimizer on a .clar contract."""
    try:
        result = optimize(
            file_path=str(file_path),
            model=model,
            json_output=json_output,
            client=_get_client(),
            skill_loader=_load_skill,
            verbose=verbose,
        )
    except Exception as exc:
        raise click.ClickException(str(exc)) from exc

    payload = result.to_dict()

    if json_output:
        click.echo(json.dumps(payload, indent=2))
    else:
        print_optimization_result(result, console=console)

    _write_output(output_file, payload)


@cli.command(name="translate")
@click.argument("file_path", type=click.Path(exists=True, dir_okay=False, path_type=Path))
@_common_options
def translate_cmd(file_path: Path, json_output: bool, output_file: str | None, model: str, verbose: bool) -> None:
    """Run clarity-translator on a Solidity file and emit Clarity."""
    try:
        result = translate(
            file_path=str(file_path),
            model=model,
            json_output=json_output,
            client=_get_client(),
            skill_loader=_load_skill,
            verbose=verbose,
        )
    except Exception as exc:
        raise click.ClickException(str(exc)) from exc

    payload = result.to_dict()

    if json_output:
        click.echo(json.dumps(payload, indent=2))
    else:
        print_translation_result(result, console=console)

    _write_output(output_file, payload)


@cli.command(name="bench")
@click.argument("file_path", type=click.Path(exists=True, dir_okay=False, path_type=Path))
@_common_options
def bench_cmd(file_path: Path, json_output: bool, output_file: str | None, model: str, verbose: bool) -> None:
    """Run auditor across all benchmark vulnerabilities and report recall."""
    try:
        result = bench(
            file_path=str(file_path),
            model=model,
            client=_get_client(),
            skill_loader=_load_skill,
            verbose=verbose,
        )
    except Exception as exc:
        raise click.ClickException(str(exc)) from exc

    payload = result.to_dict()

    if json_output:
        click.echo(json.dumps(payload, indent=2))
    else:
        print_bench_result(result, console=console)

    _write_output(output_file, payload)


if __name__ == "__main__":
    cli()
