"""Module with the `main` method."""

import sys
from collections import Counter
from enum import Enum
from pathlib import Path

from fast_as_code import YamlRepoLoader
from fast_as_code.exceptions import FastAsCodeError
from pydantic import ValidationError
from rich.console import Console
from typer import Context, Option, Typer

from relac.mcp_model import McpModel
from relac.model import (
    Book,
    BookCollection,
    Contributor,
    ReadingList,
    Series,
    Work,
    WorkEdition,
)

from .relac import Relac

app = Typer(name='relac')


@app.callback()
def context(
    ctx: Context,
    project_path: Path = Option(
        default=Path('.'),
        help='The diretory with the YAML definitions.',
        envvar='RELAC_PROJECT_PATH',
    ),
) -> None:
    """Default context for all CLI operations."""
    repo_loader = YamlRepoLoader(repo_path=project_path)
    console = Console()
    ctx.obj = {'relac': Relac(repo_loader=repo_loader), 'console': console}

    try:
        ctx.obj['relac'].import_data()
    except (FastAsCodeError, ValidationError) as exc:
        console.print(f'[red][b]ERROR: [/b][/red] {exc}')
        sys.exit(1)


@app.command(
    name='create-static-webpage',
    help='Create a static webpage for the Relac repository',
)
def create_static_webpage(ctx: Context, output: Path) -> None:
    """Create the static webpage."""
    relac: Relac = ctx.obj['relac']
    theme_module = 'relac_theme_default'  # TODO: Make this configurable
    relac.create_static_webpage(theme_module=theme_module, output=output)


class McpTransport(Enum):
    """The supported MCP transports."""

    STDIO = 'stdio'
    STREAMABLE_HTTP = 'streamable-http'


@app.command(
    name='start-mcp-server',
    help='Start the MCP server for the Relac repository',
)
def start_mcp_server(
    ctx: Context,
    transport: McpTransport = Option(
        default=McpTransport.STDIO, help='The MCP transport mode'
    ),
) -> None:
    """Start the MCP server."""
    console: Console = ctx.obj['console']
    try:
        from .mcp_server import create_mcp_server  # noqa: I001, PLC0415
    except ImportError:
        console.print(
            '[red][b]ERROR:[/b] MCP not installed! Install '
            r'with `pip install relac\[mcp]`[/red]',
        )
        sys.exit(1)

    mcp_models = [
        McpModel(name='books', model=Book),
        McpModel(name='reading_lists', model=ReadingList),
        McpModel(name='works', model=Work),
        McpModel(name='work_editions', model=WorkEdition),
        McpModel(name='contributors', model=Contributor),
        McpModel(name='book_collections', model=BookCollection),
        McpModel(name='series', model=Series),
    ]

    mcp = create_mcp_server(ctx.obj['relac'], models=mcp_models)
    mcp.run(transport=transport.value)


@app.command(name='validate', help='Validate the Relac repository')
def validate(ctx: Context) -> None:
    """Create the static webpage."""
    console: Console = ctx.obj['console']
    console.print('[green][b]Relac repository is correct[/b][/green]')


@app.command(name='lint', help='Lint the Relac repository')
def lint(
    ctx: Context,
    use_ignores: bool = Option(
        default=True, help='Use the ignore lists for linting.'
    ),
) -> None:
    """Create the static webpage."""
    console: Console = ctx.obj['console']
    relac: Relac = ctx.obj['relac']
    findings = relac.lint_repo(use_ignores=use_ignores)

    if not findings:
        console.print('[green][b]All checks passed![/b][/green]')
        return

    console.print('')
    for finding in findings:
        console.print(
            f'[i]{finding.resource_id}[/i] - [yellow][b]{finding.id}[/b]: '
            f'[/yellow]{finding.error}'
        )

    finding_ids = Counter(finding.id for finding in findings)

    console.print('\n[b][u]Totals:[/u][/b]\n')
    for finding_id, count in finding_ids.items():
        console.print(f'> [yellow][b]{finding_id}[/yellow][/b]: {count}')
    console.print(f'\n> [red][b]Total findings: [/red][/b]: {len(findings)}\n')

    sys.exit(1)


def main() -> None:
    """Main entry point for the CLI app."""
    app()
