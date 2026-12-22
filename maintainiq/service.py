"""Shared entry point for HTTP and MCP."""

from functools import lru_cache

from .agent import Agent
from .retrieval import Tools
from .review import Review


@lru_cache(maxsize=1)
def service() -> Agent:
    return Agent(Tools(), Review())
