"""Tests for DashboardPage - status cards and sensor control."""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from PySide6.QtWidgets import QApplication, QLabel, QPushButton
from PySide6.QtTest import QTest
from PySide6.QtCore import Qt, QDeadlineTimer

from sentinelx.gui.pages.dashboard import DashboardPage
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


def test_dashboard_creation(app, bridge):
    page = DashboardPage(bridge)
    assert page is not None


def test_dashboard_has_status_cards(app, bridge):
    page = DashboardPage(bridge)
    # Should have 4 status cards
    assert hasattr(page, 'status_cards')
    assert len(page.status_cards) == 4
    expected_titles = ["Events Processed", "Anomalies Detected", "Last Anomaly", "Sensor Status"]
    for i, title in enumerate(expected_titles):
        assert page.status_cards[i].title == title


def test_dashboard_has_sensor_button(app, bridge):
    page = DashboardPage(bridge)
    assert hasattr(page, 'sensor_button')
    assert isinstance(page.sensor_button, QPushButton)
    assert page.sensor_button.text() == "Start Monitoring"
    assert page.sensor_button.property("running") is False


def _wait_until(predicate, timeout_ms=2000):
    """Poll until predicate() is truthy or timeout elapses.

    Cross-thread Qt signal delivery from the bridge's asyncio worker is
    variable (~40-200ms observed), so a fixed qWait cannot reliably observe
    it; poll instead.
    """
    deadline = QDeadlineTimer(timeout_ms)
    while not predicate() and not deadline.hasExpired():
        QTest.qWait(20)
    return predicate()


def test_sensor_button_toggles_state(app, bridge):
    page = DashboardPage(bridge)
    # Initial state: not running
    assert page.sensor_button.property("running") is False
    assert page.sensor_button.text() == "Start Monitoring"

    # Click to start
    page.sensor_button.click()
    assert _wait_until(lambda: page.sensor_button.property("running") is True)
    assert page.sensor_button.text() == "Stop Monitoring"

    # Click to stop
    page.sensor_button.click()
    assert _wait_until(lambda: page.sensor_button.property("running") is False)
    assert page.sensor_button.text() == "Start Monitoring"


def test_status_card_updates_from_bridge(app, bridge):
    page = DashboardPage(bridge)
    # Emit status update from bridge
    bridge.status_updated.emit({
        "events_processed": 42,
        "anomalies_detected": 3,
        "last_anomaly": "Suspicious process",
        "running": True
    })
    QTest.qWait(50)

    # Verify cards updated
    cards = page.status_cards
    assert "42" in cards[0].value_label.text()
    assert "3" in cards[1].value_label.text()
    assert "Suspicious" in cards[2].value_label.text()
    assert "Running" in cards[3].value_label.text()


def test_monitoring_state_changed_signal(app, bridge):
    page = DashboardPage(bridge)
    # Emit monitoring state change
    bridge.monitoring_state_changed.emit(True)
    QTest.qWait(50)

    assert page.sensor_button.property("running") is True
    assert page.sensor_button.text() == "Stop Monitoring"

    bridge.monitoring_state_changed.emit(False)
    QTest.qWait(50)

    assert page.sensor_button.property("running") is False
    assert page.sensor_button.text() == "Start Monitoring"