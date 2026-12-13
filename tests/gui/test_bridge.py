# tests/gui/test_bridge.py
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from sentinelx.gui.bridge import SentinelBridge


@pytest.fixture
def mock_cli():
    cli = MagicMock()
    cli.get_status = AsyncMock(return_value={"running": True, "events_processed": 100, "anomalies_detected": 3})
    cli.start_monitoring = AsyncMock()
    cli.stop_monitoring = AsyncMock()
    cli.handle_user_query = AsyncMock(return_value="AI explanation")
    return cli


def test_bridge_initialization(mock_cli):
    with patch('sentinelx.gui.bridge.SentinelCLI', return_value=mock_cli):
        bridge = SentinelBridge()
        assert bridge.cli == mock_cli


@pytest.mark.asyncio
async def test_bridge_start_monitoring(mock_cli):
    with patch('sentinelx.gui.bridge.SentinelCLI', return_value=mock_cli):
        bridge = SentinelBridge()
        await bridge.start_monitoring()
        mock_cli.start_monitoring.assert_called_once()


@pytest.mark.asyncio
async def test_bridge_stop_monitoring(mock_cli):
    with patch('sentinelx.gui.bridge.SentinelCLI', return_value=mock_cli):
        bridge = SentinelBridge()
        await bridge.stop_monitoring()
        mock_cli.stop_monitoring.assert_called_once()


@pytest.mark.asyncio
async def test_bridge_query_ai(mock_cli):
    with patch('sentinelx.gui.bridge.SentinelCLI', return_value=mock_cli):
        bridge = SentinelBridge()
        result = await bridge.query_ai("explain this anomaly")
        assert result == "AI explanation"
        mock_cli.handle_user_query.assert_called_once_with("explain this anomaly")


def test_bridge_get_status(mock_cli):
    with patch('sentinelx.gui.bridge.SentinelCLI', return_value=mock_cli):
        bridge = SentinelBridge()
        status = bridge.get_status()
        assert status == {"running": True, "events_processed": 100, "anomalies_detected": 3}


def test_bridge_signals_exist():
    bridge = SentinelBridge.__new__(SentinelBridge)
    assert hasattr(bridge, 'status_updated')
    assert hasattr(bridge, 'anomaly_detected')
    assert hasattr(bridge, 'explanation_ready')
    assert hasattr(bridge, 'error_occurred')
    assert hasattr(bridge, 'monitoring_state_changed')