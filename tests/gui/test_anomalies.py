"""Tests for AnomaliesPage - anomaly table and explanation panel."""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt

from sentinelx.gui.pages.anomalies import AnomaliesPage
from sentinelx.gui.bridge import SentinelBridge


@pytest.fixture
def app():
    return QApplication.instance() or QApplication([])


@pytest.fixture
def bridge():
    mock_cli = MagicMock()
    mock_cli.get_status = AsyncMock(return_value={"running": False, "events_processed": 0, "anomalies_detected": 0, "last_anomaly": None})
    mock_cli.start_monitoring = AsyncMock()
    mock_cli.stop_monitoring = AsyncMock()
    mock_cli.handle_user_query = AsyncMock(return_value="AI explanation")
    with patch('sentinelx.gui.bridge.SentinelCLI', return_value=mock_cli):
        b = SentinelBridge()
        yield b
    b._stop_asyncio_loop()


def test_anomalies_page_creation(app, bridge):
    page = AnomaliesPage(bridge)
    assert page.bridge == bridge


def test_anomalies_table_has_columns(app, bridge):
    page = AnomaliesPage(bridge)
    model = page.table.model()
    assert model.columnCount() == 5  # Time, Severity, Type, Process, Description


def test_anomaly_detected_signal_adds_row(app, bridge):
    page = AnomaliesPage(bridge)
    initial_rows = page.table.model().rowCount()
    bridge.anomaly_detected.emit({
        "timestamp": "2026-12-13T10:30:00",
        "severity": "high",
        "type": "process_injection",
        "process": "malware.exe",
        "description": "Suspicious memory allocation"
    })
    assert page.table.model().rowCount() == initial_rows + 1


def test_row_selection_triggers_explanation(app, bridge):
    page = AnomaliesPage(bridge)
    # Add a row first
    bridge.anomaly_detected.emit({
        "timestamp": "2026-12-13T10:30:00",
        "severity": "high",
        "type": "process_injection",
        "process": "malware.exe",
        "description": "Suspicious memory allocation"
    })
    # Mock bridge.query_ai
    mock_query = MagicMock()
    bridge.query_ai = mock_query
    # Select first row
    page.table.selectRow(0)
    # Should trigger AI query
    mock_query.assert_called()


def test_explanation_panel_updates(app, bridge):
    page = AnomaliesPage(bridge)
    bridge.explanation_ready.emit("This is a **threat explanation**.")
    assert "threat explanation" in page.explanation_panel.browser.toPlainText().lower()


def test_toolbar_filter_by_severity(app, bridge):
    page = AnomaliesPage(bridge)
    assert page.severity_filter.count() == 5  # All, Critical, High, Medium, Low