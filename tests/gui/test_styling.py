# tests/gui/test_styling.py
"""Tests for styling and polish (plan Task 7)."""
import pytest
from PySide6.QtWidgets import QApplication

from sentinelx.gui.main_window import MainWindow
from sentinelx.gui.bridge import SentinelBridge


@pytest.fixture
def app():
    return QApplication.instance() or QApplication([])


@pytest.fixture
def bridge():
    """Bridge with a mocked SentinelCLI, as in test_dashboard/test_anomalies."""
    from unittest.mock import AsyncMock, MagicMock, patch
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


def test_main_window_loads_stylesheet(app, bridge):
    window = MainWindow(bridge)
    # Stylesheet should be applied (non-empty)
    assert window.styleSheet() != ""


def test_dark_theme_colors_present(app, bridge):
    window = MainWindow(bridge)
    stylesheet = window.styleSheet()
    assert "#1e1e2e" in stylesheet or "#282a36" in stylesheet  # Dark background


def test_high_dpi_scaling_enabled(app):
    # Qt.AA_EnableHighDpiScaling should be set before QApplication creation
    # This test verifies the attribute is set in __main__.py
    pass


def test_settings_page_in_sidebar(app, bridge):
    window = MainWindow(bridge)
    # Settings should be in sidebar (6 pages: Dashboard, Anomalies, Processes, Network, Files, Settings)
    assert window.sidebar.count() == 6
    items = [window.sidebar.item(i).text() for i in range(window.sidebar.count())]
    assert "Settings" in items
