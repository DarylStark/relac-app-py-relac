"""Tests for the MCP part of the application."""

import json
from pathlib import Path

import pytest
from mcp import Client
from mcp.types import TextContent

from relac.mcp_model import McpModel
from relac.mcp_server import create_mcp_server
from relac.model import Book
from relac.relac import Relac
from relac.yaml_repo_loader import YamlRepoLoader


@pytest.mark.anyio
async def test_get_books(simple_project_folder: Path) -> None:
    """Test the retrieval of books using the MCP server."""
    relac = Relac(YamlRepoLoader(simple_project_folder))
    relac.import_data()
    server = create_mcp_server(relac, [McpModel(name='books', model=Book)])

    async with Client(server) as client:
        result = await client.call_tool('get_books', {})

    assert len(result.content) == 1
    content = result.content[0]
    assert isinstance(content, TextContent)
    model = json.loads(content.text)
    assert 'book.john_williams__stoner__vintage_classic_red_spine' in model
