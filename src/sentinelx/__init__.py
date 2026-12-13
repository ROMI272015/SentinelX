"""SentinelX: AI-powered endpoint protection and REA security engine."""

__version__ = "0.1.0"

from sentinelx.cli import SentinelCLI, run_cli, handle_user_query

__all__ = [
    "SentinelCLI",
    "run_cli",
    "handle_user_query",
]