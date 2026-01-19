"""
FastCore - A production-grade ASGI web framework.

Public API - only these are guaranteed stable across versions.
"""
from fastcore.applications import FastCore
from fastcore.plugins import Plugin

__version__ = "0.1.0"
__all__ = ["FastCore", "Plugin"]

# Semantic versioning: MAJOR.MINOR.PATCH
# MAJOR: Breaking changes
# MINOR: New features (backward compatible)
# PATCH: Bug fixes