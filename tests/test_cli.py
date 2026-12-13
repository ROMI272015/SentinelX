"""Tests for Interactive CLI."""

import pytest
from unittest.mock import AsyncMock, patch, MagicMock
import asyncio


def test_cli_can_start():
    """CLI can be instantiated and started."""
    from sentinelx.cli import SentinelCLI

    cli = SentinelCLI()
    assert cli is not None


def test_handle_user_query():
    """CLI handles user queries."""
    from sentinelx.cli import SentinelCLI

    cli = SentinelCLI()
    # Test with a simple query
    result = asyncio.run(cli.handle_user_query("What processes are running?"))
    assert isinstance(result, str)
    assert len(result) > 0


def test_cli_status_display():
    """CLI can display status."""
    from sentinelx.cli import SentinelCLI

    cli = SentinelCLI()
    # get_status is async (the GUI bridge awaits it on the asyncio worker)
    status = asyncio.run(cli.get_status())
    assert isinstance(status, dict)
    assert "running" in status
    assert "events_processed" in status


def test_cli_threat_query():
    """CLI handles threat-specific queries."""
    from sentinelx.cli import SentinelCLI

    cli = SentinelCLI()
    # Mock an anomaly event
    from sentinelx.anomaly_engine import AnomalyEvent
    event = AnomalyEvent(
        invariant_violation="untrusted_parent_shell",
        severity="high",
        attack_chain_summary="test",
        affected_agents=["agent:1"],
        affected_resources=[],
    )
    cli.last_anomaly = event
    result = asyncio.run(cli.handle_user_query("explain the last threat"))
    assert "untrusted" in result.lower() or "shell" in result.lower()


@pytest.mark.asyncio
async def test_cli_run_loop():
    """CLI run loop can be started and stopped."""
    from sentinelx.cli import SentinelCLI

    cli = SentinelCLI()
    # Start the CLI in background
    task = asyncio.create_task(cli.run())
    await asyncio.sleep(0.1)
    cli.stop()
    await asyncio.wait_for(task, timeout=1.0)
    # Should complete without error