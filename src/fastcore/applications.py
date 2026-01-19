"""
Main application class - the entry point for FastCore framework.

This is equivalent to FastAPI() - the main object developers instantiate.
"""
from typing import Any, Awaitable, Callable, Dict, List, Optional
import asyncio
from concurrent.futures import ThreadPoolExecutor

from fastcore._internal.utils import is_async_callable
from fastcore.plugins.base import Plugin

# ASGI type hints (for clarity)
ASGIScope = Dict[str, Any]
ASGIReceive = Callable[[], Awaitable[Dict[str, Any]]]
ASGISend = Callable[[Dict[str, Any]], Awaitable[None]]
ASGIApp = Callable[[ASGIScope, ASGIReceive, ASGISend], Awaitable[None]]


class FastCore:
    """
    The main application class.

    This is the ASGI application that ASGI servers (uvicorn, hypercorn) will call.

    Architecture decisions:
    - Implements ASGI 3.0 interface: async callable(scope, receive, send)
    - Manages global state (routes, middleware, plugins)
    - Delegates to specialized subsystems (router, middleware stack, etc.)
    - Thread-safe: can handle multiple concurrent requests

    Why it's designed this way:
    - Single entry point for developers (like Flask(), FastAPI())
    - Encapsulates all framework state
    - ASGI servers just need to call this object
    - Clean separation: app manages "what", ASGI server manages "how"
    """

    def __init__(
            self,
            *,
            title: str = "FastCore API",
            version: str = "0.1.0",
            debug: bool = False,
            max_workers: Optional[int] = None,
    ) -> None:
        """
        Initialize the application.

        Args:
            title: API title (for OpenAPI docs)
            version: API version
            debug: Enable debug mode (detailed errors, auto-reload)
            max_workers: Thread pool size for sync handlers (None = CPU count * 5)

        Why max_workers matters:
        - Sync handlers run in threads (blocking operations)
        - Too few: slow response under load
        - Too many: high memory usage, context switching overhead
        - Default (CPU * 5): good balance for I/O bound work
        """
        self.title = title
        self.version = version
        self.debug = debug

        # Thread pool for sync handlers
        # Why ThreadPoolExecutor:
        # - Sync handlers block (e.g., time.sleep, blocking DB calls)
        # - Can't block event loop → use threads
        # - ThreadPoolExecutor manages thread lifecycle
        self._executor = ThreadPoolExecutor(max_workers=max_workers)

        # Plugin system (day one architecture)
        self._plugins: List[Plugin] = []

        # Placeholder for future phases
        self._routes: List[Any] = []  # Phase 2: Routing
        self._middleware: List[Any] = []  # Phase 3: Middleware
        self._startup_handlers: List[Callable] = []  # Phase 3: Lifespan
        self._shutdown_handlers: List[Callable] = []

        # State that can be accessed in handlers
        self.state: Dict[str, Any] = {}

    async def __call__(
            self,
            scope: ASGIScope,
            receive: ASGIReceive,
            send: ASGISend,
    ) -> None:
        """
        ASGI 3.0 application interface.

        This is what makes FastCore an ASGI application.
        ASGI servers call this method for every connection.

        Why async:
        - ASGI spec requires async
        - Non-blocking I/O
        - Can handle thousands of connections per thread

        Args:
            scope: Connection metadata (type, path, headers, etc.)
            receive: Async callable to get request body/events
            send: Async callable to send response

        Flow:
        1. Server accepts connection
        2. Server creates scope dict
        3. Server calls: await app(scope, receive, send)
        4. App reads via receive(), writes via send()
        5. App returns → connection handled
        """
        # Phase 0: Just handle HTTP with a dummy response
        # Later phases will add routing, middleware, etc.

        scope_type = scope["type"]

        if scope_type == "lifespan":
            # Lifespan protocol (startup/shutdown)
            # Phase 3 will implement this properly
            await self._handle_lifespan(scope, receive, send)
        elif scope_type == "http":
            # HTTP request
            await self._handle_http(scope, receive, send)
        elif scope_type == "websocket":
            # WebSocket connection
            # Phase 10 will implement this
            await self._handle_websocket(scope, receive, send)
        else:
            # Unknown scope type - protocol error
            raise RuntimeError(f"Unknown ASGI scope type: {scope_type}")

    async def _handle_lifespan(
            self,
            scope: ASGIScope,
            receive: ASGIReceive,
            send: ASGISend,
    ) -> None:
        """
        Handle lifespan events (startup/shutdown).

        Why lifespan exists:
        - Application needs to initialize resources (DB pools, caches)
        - Application needs to cleanup on shutdown
        - ASGI spec provides protocol for this

        Protocol:
        1. Server sends: {'type': 'lifespan.startup'}
        2. App initializes, then sends: {'type': 'lifespan.startup.complete'}
        3. App runs...
        4. Server sends: {'type': 'lifespan.shutdown'}
        5. App cleans up, sends: {'type': 'lifespan.shutdown.complete'}
        """
        while True:
            message = await receive()

            if message["type"] == "lifespan.startup":
                # Run startup handlers (Phase 3)
                # For now, just acknowledge
                await send({"type": "lifespan.startup.complete"})

            elif message["type"] == "lifespan.shutdown":
                # Run shutdown handlers (Phase 3)
                # Cleanup thread pool
                self._executor.shutdown(wait=True)
                await send({"type": "lifespan.shutdown.complete"})
                return

    async def _handle_http(
            self,
            scope: ASGIScope,
            receive: ASGIReceive,
            send: ASGISend,
    ) -> None:
        """
        Handle HTTP request.

        Phase 0: Minimal dummy response
        Future phases will:
        - Phase 1: Parse request properly
        - Phase 2: Route to handler
        - Phase 3: Run through middleware
        - Phase 4: Inject dependencies
        - Phase 5: Validate with Pydantic
        """
        # Dummy response: Just echo the path
        path = scope["path"]
        response_body = f"FastCore Phase 0\nPath: {path}".encode()

        # ASGI response protocol:
        # 1. Send headers
        await send({
            "type": "http.response.start",
            "status": 200,
            "headers": [
                [b"content-type", b"text/plain"],
                [b"content-length", str(len(response_body)).encode()],
            ],
        })

        # 2. Send body
        await send({
            "type": "http.response.body",
            "body": response_body,
        })

    async def _handle_websocket(
            self,
            scope: ASGIScope,
            receive: ASGIReceive,
            send: ASGISend,
    ) -> None:
        """Handle WebSocket connection (Phase 10)."""
        # For now, reject WebSocket connections
        await send({
            "type": "websocket.close",
            "code": 1003,  # Unsupported
        })

    def add_plugin(self, plugin: Plugin) -> None:
        """
        Register a plugin.

        Why plugins from day one:
        - Extensibility is architectural, not a feature
        - Hard to retrofit later
        - Enables ecosystem (fastcore-sqlalchemy, fastcore-redis, etc.)

        Args:
            plugin: Plugin instance to register
        """
        self._plugins.append(plugin)
        plugin.on_register(self)