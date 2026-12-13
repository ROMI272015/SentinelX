# src/sentinelx/gui/pages/settings_page.py
"""Settings page widget embedding SettingsDialog configuration layout — plan Task 6/7."""
from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel
from sentinelx.gui.bridge import SentinelBridge
from sentinelx.gui.pages.settings import SettingsDialog


class SettingsPage(QWidget):
    """Page wrapper for Settings dialog components to embed in MainWindow sidebar."""

    def __init__(self, bridge: SentinelBridge):
        super().__init__()
        self.bridge = bridge
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)

        title = QLabel("Settings & Configuration")
        title.setObjectName("TitleLabel")
        layout.addWidget(title)

        # Instantiate settings dialog widgets into layout
        self.settings_dialog = SettingsDialog(bridge)
        # Reparent dialog layout/widget contents into page layout
        layout.addWidget(self.settings_dialog)
