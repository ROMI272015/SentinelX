"""Dashboard page with status cards and sensor control."""
import asyncio
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
    QLabel, QPushButton, QFrame
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont

from sentinelx.gui.bridge import SentinelBridge


class StatusCard(QFrame):
    """A status card showing a title, value, and subtitle."""

    def __init__(self, title: str):
        super().__init__()
        self.setObjectName("StatusCard")
        self.setFrameShape(QFrame.StyledPanel)
        self.title = title
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(4)

        # Title
        self.title_label = QLabel(self.title)
        self.title_label.setObjectName("CardTitle")
        self.title_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.title_label)

        # Value
        self.value_label = QLabel("—")
        self.value_label.setObjectName("CardValue")
        self.value_label.setAlignment(Qt.AlignCenter)
        self.value_label.setFont(QFont("Segoe UI", 24, QFont.Bold))
        layout.addWidget(self.value_label)

        # Subtitle
        self.subtitle_label = QLabel("")
        self.subtitle_label.setObjectName("CardSubtitle")
        self.subtitle_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.subtitle_label)

    def update_value(self, value: str, subtitle: str = ""):
        self.value_label.setText(str(value))
        self.subtitle_label.setText(subtitle)


class DashboardPage(QWidget):
    """Dashboard page showing system status and sensor control."""

    def __init__(self, bridge: SentinelBridge):
        super().__init__()
        self.bridge = bridge
        self.status_cards = []
        self._setup_ui()
        self._connect_signals()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(16)

        # Page title
        title = QLabel("Dashboard")
        title.setObjectName("PageTitle")
        layout.addWidget(title)

        # Status cards grid
        cards_grid = QGridLayout()
        cards_grid.setSpacing(16)

        card_titles = [
            "Events Processed",
            "Anomalies Detected",
            "Last Anomaly",
            "Sensor Status"
        ]

        for i, card_title in enumerate(card_titles):
            card = StatusCard(card_title)
            self.status_cards.append(card)
            row, col = divmod(i, 2)
            cards_grid.addWidget(card, row, col)

        layout.addLayout(cards_grid)

        # Sensor control button
        self.sensor_button = QPushButton("Start Monitoring")
        self.sensor_button.setObjectName("SensorButton")
        self.sensor_button.setProperty("running", False)
        self.sensor_button.setFixedHeight(50)
        self.sensor_button.clicked.connect(self._on_sensor_clicked)
        layout.addWidget(self.sensor_button)

        layout.addStretch()

    def _connect_signals(self):
        self.bridge.status_updated.connect(self._on_status_updated)
        self.bridge.monitoring_state_changed.connect(self._on_monitoring_state_changed)

    def _on_sensor_clicked(self):
        running = self.sensor_button.property("running")
        if running:
            asyncio.run_coroutine_threadsafe(self.bridge.stop_monitoring(), self.bridge._asyncio_loop)
        else:
            asyncio.run_coroutine_threadsafe(self.bridge.start_monitoring(), self.bridge._asyncio_loop)

    def _on_status_updated(self, status: dict):
        self.status_cards[0].update_value(status.get("events_processed", "—"))
        self.status_cards[1].update_value(status.get("anomalies_detected", "—"))
        self.status_cards[2].update_value(status.get("last_anomaly", "—"))
        running = status.get("running", False)
        self.status_cards[3].update_value("Running" if running else "Stopped")

    def _on_monitoring_state_changed(self, running: bool):
        self.sensor_button.setProperty("running", running)
        self.sensor_button.setText("Stop Monitoring" if running else "Start Monitoring")
        # Force style update
        self.sensor_button.style().unpolish(self.sensor_button)
        self.sensor_button.style().polish(self.sensor_button)