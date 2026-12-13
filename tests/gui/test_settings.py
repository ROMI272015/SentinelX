# tests/gui/test_settings.py
"""Tests for the Settings dialog (plan Task 6)."""
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from PySide6.QtWidgets import QApplication, QLineEdit

from sentinelx.gui.bridge import SentinelBridge
from sentinelx.gui.pages.settings import SettingsDialog


@pytest.fixture
def app():
    return QApplication.instance() or QApplication([])


@pytest.fixture
def bridge():
    """Bridge with a mocked SentinelCLI, as in test_dashboard/test_anomalies."""
    mock_cli = MagicMock()
    mock_cli.get_status = AsyncMock(
        return_value={"running": False, "events_processed": 0, "anomalies_detected": 0}
    )
    mock_cli.start_monitoring = AsyncMock()
    mock_cli.stop_monitoring = AsyncMock()
    mock_cli.handle_user_query = AsyncMock(return_value="ok")
    with patch("sentinelx.gui.bridge.SentinelCLI", return_value=mock_cli):
        b = SentinelBridge()
        yield b
        b._stop_asyncio_loop()


def test_settings_dialog_creation(app, bridge):
    dialog = SettingsDialog(bridge)
    assert dialog.windowTitle() == "Settings"


def test_settings_has_llm_provider_combo(app, bridge):
    dialog = SettingsDialog(bridge)
    assert hasattr(dialog, "llm_provider_combo")
    assert dialog.llm_provider_combo.count() == 4  # Ollama, OpenAI, Anthropic, None


def test_settings_has_api_key_fields(app, bridge):
    dialog = SettingsDialog(bridge)
    assert hasattr(dialog, "api_key_input")
    assert dialog.api_key_input.echoMode() == QLineEdit.Password


def test_settings_has_model_selection(app, bridge):
    dialog = SettingsDialog(bridge)
    assert hasattr(dialog, "model_combo")


def test_settings_has_monitoring_options(app, bridge):
    dialog = SettingsDialog(bridge)
    assert hasattr(dialog, "etw_path_input")
    assert hasattr(dialog, "poll_interval_spin")


def test_settings_save_emits_config(app, bridge):
    dialog = SettingsDialog(bridge)
    bridge.save_config = MagicMock()
    dialog.accept()
    bridge.save_config.assert_called_once()
    saved = bridge.save_config.call_args[0][0]
    assert "provider" in saved
    assert "poll_interval" in saved
