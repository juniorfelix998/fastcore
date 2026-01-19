from typing import Any


def is_async_callable(obj: Any) -> bool:
    """
    Check if an object is an async callable (coroutine function).

    Why this exists:
    - We need to distinguish between sync and async handlers
    - inspect.iscoroutinefunction() doesn't work for all cases
    - Handles classes with __call__, methods, etc.

    Args:
        obj: Any callable object

    Returns:
        True if object is async callable
    """
    import asyncio
    import inspect

    # Check if it's a coroutine function directly
    if inspect.iscoroutinefunction(obj):
        return True

    # Check if it has __call__ and that's async
    if hasattr(obj, "__call__"):
        return inspect.iscoroutinefunction(obj.__call__)

    return False