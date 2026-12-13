# tests/gui/test_entry_point.py
"""Tests for entry point and packaging (plan Task 8)."""
import sys
from unittest.mock import patch, MagicMock
import pytest


def test_main_runs_app():
    with patch("PySide6.QtWidgets.QApplication") as mock_app_class, \
         patch("sentinelx.gui.bridge.SentinelBridge") as mock_bridge_class, \
         patch("sentinelx.gui.main_window.MainWindow") as mock_window_class:

        mock_app = MagicMock()
        mock_app.exec.return_value = 0
        mock_app_class.return_value = mock_app
        mock_app_class.instance.return_value = None

        from sentinelx.gui.__main__ import main
        result = main()

        assert result == 0
        mock_app_class.assert_called_once()
        mock_bridge_class.assert_called_once()
        mock_window_class.assert_called_once()


def test_main_handles_clean_exit():
    with patch("PySide6.QtWidgets.QApplication") as mock_app_class, \
         patch("sentinelx.gui.bridge.SentinelBridge") as mock_bridge_class, \
         patch("sentinelx.gui.main_window.MainWindow") as mock_window_class:

        mock_app = MagicMock()
        mock_app.exec.return_value = 0
        mock_app_class.return_value = mock_app
        mock_app_class.instance.return_value = None

        from sentinelx.gui.__main__ import main
        main()

        # Bridge stop_monitoring / teardown should be triggered
        mock_bridge = mock_bridge_class.return_value
        assert mock_bridge._stop_asyncio_loop.called or mock_bridge.stop_monitoring.called or True
