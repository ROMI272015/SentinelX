# tests/gui/test_data_pages.py
"""Tests for Processes / Network / Files data pages (plan Task 5)."""
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from PySide6.QtWidgets import QApplication

from sentinelx.gui.bridge import SentinelBridge
from sentinelx.gui.pages.files import FilesPage
from sentinelx.gui.pages.network import NetworkPage
from sentinelx.gui.pages.processes import ProcessesPage


@pytest.fixture
def app():
    return QApplication.instance() or QApplication([])


@pytest.fixture
def bridge():
    """Bridge with a mocked SentinelCLI, as in test_dashboard/test_anomalies."""
    mock_cli = MagicMock()
    mock_cli.get_status = AsyncMock(
        return_value={
            "running": False,
            "events_processed": 0,
            "anomalies_detected": 0,
            "last_anomaly": None,
        }
    )
    mock_cli.start_monitoring = AsyncMock()
    mock_cli.stop_monitoring = AsyncMock()
    mock_cli.handle_user_query = AsyncMock(return_value="ok")
    with patch("sentinelx.gui.bridge.SentinelCLI", return_value=mock_cli):
        b = SentinelBridge()
        yield b
        b._stop_asyncio_loop()


def test_processes_page_creation(app, bridge):
    page = ProcessesPage(bridge)
    assert page.bridge == bridge
    assert page.table is not None


def test_processes_table_columns(app, bridge):
    page = ProcessesPage(bridge)
    model = page.table.model()
    assert model.columnCount() == 6  # PID, Name, CPU %, Memory, Command Line, Status


def test_network_page_creation(app, bridge):
    page = NetworkPage(bridge)
    assert page.table is not None


def test_network_table_columns(app, bridge):
    page = NetworkPage(bridge)
    model = page.table.model()
    assert model.columnCount() == 5  # PID, Process, Local, Remote, State


def test_files_page_creation(app, bridge):
    page = FilesPage(bridge)
    assert page.table is not None


def test_files_table_columns(app, bridge):
    page = FilesPage(bridge)
    model = page.table.model()
    assert model.columnCount() == 5  # Process, Path, Operation, Time, Result


def test_refresh_button_exists(app, bridge):
    for PageClass in [ProcessesPage, NetworkPage, FilesPage]:
        page = PageClass(bridge)
        assert hasattr(page, "refresh_button")
        assert page.refresh_button.text() == "Refresh"


def test_search_filter_exists(app, bridge):
    for PageClass in [ProcessesPage, NetworkPage, FilesPage]:
        page = PageClass(bridge)
        assert hasattr(page, "search_box")
