"""One server for both parts: /mcp and /.well-known go to the MCP server, the rest to Django."""
import os

from django.core.asgi import get_asgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django_app = get_asgi_application()

from mcpserver.server import app as mcp_app  # noqa: E402  (needs Django set up first)


async def application(scope, receive, send):
    path = scope.get("path", "")
    if scope["type"] == "lifespan" or path == "/mcp" or path.startswith(("/mcp/", "/.well-known/")):
        return await mcp_app(scope, receive, send)
    return await django_app(scope, receive, send)