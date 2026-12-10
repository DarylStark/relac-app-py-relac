"""A dataclass that tells the MCP server to expose a certain moel."""

from dataclasses import dataclass

from relac.model import ResourceBase


@dataclass
class McpModel:
    """Model that is exposed in Mcp."""

    name: str
    model: type[ResourceBase]
