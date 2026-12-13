"""Main window with sidebar navigation for SentinelX GUI."""
from pathlib import Path
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QHBoxLayout, QVBoxLayout,
    QListWidget, QStackedWidget, QLabel, QStatusBar
)
from PySide6.QtCore import Qt

from sentinelx.gui.bridge import SentinelBridge
from sentinelx.gui.pages.dashboard import DashboardPage
from sentinelx.gui.pages.anomalies import AnomaliesPage
from sentinelx.gui.pages.processes import ProcessesPage
from sentinelx.gui.pages.network import NetworkPage
from sentinelx.gui.pages.files import FilesPage
from sentinelx.gui.pages.settings_page import SettingsPage


class MainWindow(QMainWindow):
    """Main application window with sidebar navigation."""

    def __init__(self, bridge: SentinelBridge):
        super().__init__()
        self.bridge = bridge
        self.setWindowTitle("SentinelX")
        self.setMinimumSize(1000, 700)
        self._setup_ui()
        self._setup_sidebar()
        self._load_stylesheet()

    def closeEvent(self, event):
        """Stop monitoring and cleanup on window close."""
        import asyncio
        if self.bridge and self.bridge._asyncio_loop:
            future = asyncio.run_coroutine_threadsafe(self.bridge.stop_monitoring(), self.bridge._asyncio_loop)
            try:
                future.result(timeout=2.0)
            except Exception:
                pass
        event.accept()

    def _load_stylesheet(self):
        qss_path = Path(__file__).parent / "resources" / "styles.qss"
        if qss_path.exists():
            self.setStyleSheet(qss_path.read_text())

    def _setup_ui(self):
        # Central widget with horizontal layout
        central = QWidget()
        self.setCentralWidget(central)
        layout = QHBoxLayout(central)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # Sidebar
        self.sidebar = QListWidget()
        self.sidebar.setFixedWidth(220)
        self.sidebar.setObjectName("Sidebar")
        layout.addWidget(self.sidebar)

        # Stacked widget for pages
        self.stacked_widget = QStackedWidget()
        self.stacked_widget.setObjectName("PageStack")
        layout.addWidget(self.stacked_widget, 1)

        # Status bar
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("Ready")

    def _setup_sidebar(self):
        page_factories = [
            ("Dashboard", lambda: DashboardPage(self.bridge)),
            ("Anomalies", lambda: AnomaliesPage(self.bridge)),
            ("Processes", lambda: ProcessesPage(self.bridge)),
            ("Network", lambda: NetworkPage(self.bridge)),
            ("Files", lambda: FilesPage(self.bridge)),
            ("Settings", lambda: SettingsPage(self.bridge)),
        ]

        for name, factory in page_factories:
            self.sidebar.addItem(name)
            page_widget = factory()
            self.stacked_widget.addWidget(page_widget)

        # Connect sidebar selection to stacked widget
        self.sidebar.currentRowChanged.connect(self.stacked_widget.setCurrentIndex)

        # Select first item by default
        self.sidebar.setCurrentRow(0)