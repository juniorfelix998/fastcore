"""
Base plugin system for extensibility.

Why plugins from day one:
- Architectural decision, not a feature
- Enables ecosystem growth (ORM, auth, monitoring, etc.)
- Provides hooks into framework lifecycle
- Prevents framework bloat (core stays lean)

Design:
- Simple interface: Plugin ABC with lifecycle hooks
- Plugins register on app initialization
- Can modify app state, add routes, inject dependencies
"""
from abc import ABC, abstractmethod
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from fastcore.applications import FastCore


class Plugin(ABC):
    """
    Base class for FastCore plugins.

    Plugins can:
    - Add routes programmatically
    - Register middleware
    - Inject dependencies
    - Add startup/shutdown handlers
    - Modify OpenAPI schema
    - Add custom exception handlers

    Example plugin:
```python
    class MetricsPlugin(Plugin):
        def on_register(self, app: FastCore) -> None:
            # Add prometheus metrics endpoint
            app.add_route("/metrics", self.metrics_handler)

        async def on_startup(self, app: FastCore) -> None:
            # Initialize metrics collector
            self.collector = PrometheusCollector()
```
    """

    @abstractmethod
    def on_register(self, app: "FastCore") -> None:
        """
        Called when plugin is registered to app.

        Use this to:
        - Add routes
        - Register middleware
        - Inject dependencies

        Args:
            app: The FastCore application instance
        """
        pass

    async def on_startup(self, app: "FastCore") -> None:
        """
        Called during app startup (lifespan).

        Use this to:
        - Initialize resources (DB connections, caches)
        - Verify configuration
        - Pre-warm caches

        Args:
            app: The FastCore application instance
        """
        pass

    async def on_shutdown(self, app: "FastCore") -> None:
        """
        Called during app shutdown (lifespan).

        Use this to:
        - Close connections
        - Flush buffers
        - Cleanup resources

        Args:
            app: The FastCore application instance
        """
        pass