"""Module with the MCP side of the application."""

# from mcp import Resource

from collections.abc import AsyncGenerator, Callable
from contextlib import asynccontextmanager

from mcp.server.mcpserver import Context, MCPServer
from mcp.server.mcpserver.resources import FunctionResource

from relac.mcp_model import McpModel
from relac.model import ResourceBase
from relac.relac import Relac


def get_relac_obj(ctx: Context) -> Relac:
    """Get the Relac object from a Context."""
    if not isinstance(ctx.request_context.lifespan_context, Relac):
        # TODO: Custom error
        raise TypeError('Wrong type for context!')
    return ctx.request_context.lifespan_context


def endpoint_to_retrieve[T: ResourceBase](
    model: type[T],
) -> Callable[[Context], dict]:
    """Generate a method to retrieve data automatically."""

    def method(ctx: Context, limit: int = 0, start: int = 0) -> dict:
        relac = get_relac_obj(ctx)
        resources = relac.database.get_all_values(model)

        if start:
            resources = resources[start:]
        if limit:
            resources = resources[0:limit]

        return {resource.id: resource.get_neat_dump() for resource in resources}

    return method


def create_mcp_server(relac: Relac, models: list[McpModel]) -> MCPServer:
    """Create the MCP server with the correct injection."""

    @asynccontextmanager
    async def app_lifespan(server: MCPServer) -> AsyncGenerator[Relac]:
        yield relac
        pass

    mcp = MCPServer(
        'Relac: ' + relac.database.get_relac_config().title,
        lifespan=app_lifespan,
    )

    for model in models:
        mcp.add_tool(
            endpoint_to_retrieve(model.model),
            name=f'get_{model.name}',
            title=f'Retrieve {model.name}',
            description=f'Get {model.name} from the library.',
        )

        def test() -> dict:
            return {}

        mcp.add_resource(
            FunctionResource.from_function(
                fn=test,
                uri=f'relac://{model.name}/all',
                name=f'all_{model.name}',
                description=f'Get all {model.name}',
                mime_type='application/json',
            )
        )

    return mcp
