"""Tests for MainWindow - the main application shell with sidebar navigation."""
import pytest
from PySide6.QtWidgets import QApplication, QStackedWidget, QListWidget
from PySide6.QtTest import QTest
from PySide6.QtCore import Qt

from sentinelx.gui.main_window import MainWindow
from sentinelx.gui.bridge import SentinelBridge


@pytest.fixture
def app():
    return QApplication.instance() or QApplication([])


@pytest.fixture
def bridge():
    return SentinelBridge()


def test_main_window_creation(app, bridge):
    window = MainWindow(bridge)
    assert window.windowTitle() == "SentinelX"
    assert window.isVisible() is False  # Not shown yet


def test_main_window_has_sidebar(app, bridge):
    window = MainWindow(bridge)
    assert hasattr(window, 'sidebar')
    assert isinstance(window.sidebar, QListWidget)
    assert window.sidebar.count() == 6  # Dashboard, Anomalies, Processes, Network, Files, Settings


def test_main_window_has_stacked_widget(app, bridge):
    window = MainWindow(bridge)
    assert hasattr(window, 'stacked_widget')
    assert isinstance(window.stacked_widget, QStackedWidget)
    assert window.stacked_widget.count() == 6  # Dashboard + 5 data pages + Settings


def test_sidebar_items_labels(app, bridge):
    window = MainWindow(bridge)
    expected = ["Dashboard", "Anomalies", "Processes", "Network", "Files"]
    for i, label in enumerate(expected):
        assert window.sidebar.item(i).text() == label


def test_sidebar_switches_pages(app, bridge):
    window = MainWindow(bridge)
    window.show()
    QTest.qWait(50)

    # Click Anomalies (index 1)
    window.sidebar.setCurrentRow(1)
    QTest.qWait(50)
    assert window.stacked_widget.currentIndex() == 1

    # Click Processes (index 2)
    window.sidebar.setCurrentRow(2)
    QTest.qWait(50)
    assert window.stacked_widget.currentIndex() == 2


def test_sidebar_selection_styling(app, bridge):
    window = MainWindow(bridge)
    # Initial selection should be Dashboard (index 0)
    assert window.sidebar.currentRow() == 0
    assert window.stacked_widget.currentIndex() == 0


def test_main_window_has_status_bar(app, bridge):
    window = MainWindow(bridge)
    assert window.statusBar() is not None


def test_main_window_minimum_size(app, bridge):
    window = MainWindow(bridge)
    assert window.minimumWidth() >= 1000
    assert window.minimumHeight() >= 700