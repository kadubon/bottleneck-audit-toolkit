from __future__ import annotations

from pathlib import Path

import typer

from .certificate import verify_file

app = typer.Typer(add_completion=False)

@app.callback()
def main() -> None:
    """BATool command line interface."""
    return


@app.command()
def verify(
    input: Path = typer.Option(..., "--input", help="Path to input JSONL"),
    out: Path = typer.Option(..., "--out", help="Path to certificate JSON"),
    human: Path = typer.Option(..., "--human", help="Path to summary text"),
    strict: bool = typer.Option(False, "--strict", help="Fail closed on ambiguity"),
) -> None:
    try:
        exit_code = verify_file(input, out, human, strict)
    except Exception as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(code=2)
    raise typer.Exit(code=exit_code)


if __name__ == "__main__":
    app()
