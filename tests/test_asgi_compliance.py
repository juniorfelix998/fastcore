"""
Test ASGI compliance.

What we're testing:
- Our app implements ASGI 3.0 correctly
- Can handle basic HTTP request
- Lifespan protocol works
- Follows spec for message formats

Why this matters:
- ASGI is a spec, not just an idea
- Non-compliant apps won't work with all servers
- These are "contract tests" - prove we follow the protocol
"""
import pytest
from typing import Any, Dict, List

from fastcore import FastCore


@pytest.mark.asyncio
async def test_asgi_interface_signature():
    """
    Test that FastCore implements ASGI callable interface.

    ASGI spec requires:
    - Async callable
    - Three parameters: scope, receive, send
    """
    app = FastCore()

    # Check it's callable
    assert callable(app)

    # Check signature via call (will test full implementation below)
    # For now, just verify it accepts the right params
    scope = {"type": "http", "method": "GET", "path": "/"}

    async def mock_receive() -> Dict[str, Any]:
        return {"type": "http.request", "body": b"", "more_body": False}

    messages: List[Dict[str, Any]] = []

    async def mock_send(message: Dict[str, Any]) -> None:
        messages.append(message)

    # Should not raise
    await app(scope, mock_receive, mock_send)

    # Should have sent at least a response
    assert len(messages) >= 2  # start + body


@pytest.mark.asyncio
async def test_http_request_basic():
    """
    Test basic HTTP request handling.

    Verifies:
    - App accepts HTTP scope
    - Sends valid http.response.start
    - Sends valid http.response.body
    - Response is correct format
    """
    app = FastCore()

    scope = {
        "type": "http",
        "asgi": {"version": "3.0"},
        "http_version": "1.1",
        "method": "GET",
        "path": "/test",
        "query_string": b"",
        "headers": [],
        "server": ("127.0.0.1", 8000),
        "client": ("127.0.0.1", 54321),
    }

    async def receive() -> Dict[str, Any]:
        # No body for GET request
        return {"type": "http.request", "body": b"", "more_body": False}

    messages: List[Dict[str, Any]] = []

    async def send(message: Dict[str, Any]) -> None:
        messages.append(message)

    await app(scope, receive, send)

    # Verify response structure
    assert len(messages) == 2

    # First message: http.response.start
    start_message = messages[0]
    assert start_message["type"] == "http.response.start"
    assert "status" in start_message
    assert start_message["status"] == 200
    assert "headers" in start_message

    # Second message: http.response.body
    body_message = messages[1]
    assert body_message["type"] == "http.response.body"
    assert "body" in body_message
    assert b"FastCore Phase 0" in body_message["body"]


@pytest.mark.asyncio
async def test_lifespan_protocol():
    """
    Test lifespan protocol (startup/shutdown).

    ASGI lifespan spec:
    1. Server sends lifespan.startup
    2. App responds lifespan.startup.complete
    3. Server sends lifespan.shutdown
    4. App responds lifespan.shutdown.complete
    """
    app = FastCore()

    scope = {"type": "lifespan", "asgi": {"version": "3.0"}}

    # Simulate lifespan messages
    messages_to_send = [
        {"type": "lifespan.startup"},
        {"type": "lifespan.shutdown"},
    ]

    send_index = 0

    async def receive() -> Dict[str, Any]:
        nonlocal send_index
        message = messages_to_send[send_index]
        send_index += 1
        return message

    responses: List[Dict[str, Any]] = []

    async def send(message: Dict[str, Any]) -> None:
        responses.append(message)

    await app(scope, receive, send)

    # Verify responses
    assert len(responses) == 2
    assert responses[0]["type"] == "lifespan.startup.complete"
    assert responses[1]["type"] == "lifespan.shutdown.complete"


@pytest.mark.asyncio
async def test_unknown_scope_type_raises():
    """
    Test that unknown scope types raise error.

    Why: ASGI spec defines http, websocket, lifespan
    Unknown types indicate protocol violation or misconfiguration
    """
    app = FastCore()

    scope = {"type": "unknown_protocol"}

    async def receive() -> Dict[str, Any]:
        return {}

    async def send(message: Dict[str, Any]) -> None:
        pass

    with pytest.raises(RuntimeError, match="Unknown ASGI scope type"):
        await app(scope, receive, send)


@pytest.mark.asyncio
async def test_app_state():
    """
    Test that app.state is available for storing shared data.

    Why: Apps need to store shared state (DB pools, config, etc.)
    """
    app = FastCore()

    # Can set arbitrary state
    app.state["db_pool"] = "mock_pool"
    app.state["config"] = {"debug": True}

    assert app.state["db_pool"] == "mock_pool"
    assert app.state["config"]["debug"] is True


def test_plugin_registration():
    """
    Test plugin system initialization.

    Verifies plugins can be registered from day one.
    """
    from fastcore.plugins import Plugin

    class MockPlugin(Plugin):
        def __init__(self):
            self.registered = False

        def on_register(self, app: FastCore) -> None:
            self.registered = True

    app = FastCore()
    plugin = MockPlugin()

    app.add_plugin(plugin)

    assert plugin.registered is True
    assert plugin in app._plugins