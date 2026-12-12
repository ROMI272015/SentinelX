"""Main window with sidebar navigation for SentinelX GUI."""
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QHBoxLayout, QVBoxLayout,
    QListWidget, QStackedWidget, QLabel, QStatusBar
)
from PySide6.QtCore import Qt

from sentinelx.gui.bridge import SentinelBridge


class MainWindow(QMainWindow):
    """Main application window with sidebar navigation."""

    def __init__(self, bridge: SentinelBridge):
        super().__init__()
        self.bridge = bridge
        self.setWindowTitle("SentinelX")
        self.setMinimumSize(1000, 700)
        self._setup_ui()
        self._setup_sidebar()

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
        pages = ["Dashboard", "Anomalies", "Processes", "Network", "Files"]

        for i, name in enumerate(pages):
            self.sidebar.addItem(name)
            # Add placeholder widget for each page
            placeholder = QWidget()
            placeholder_layout = QVBoxLayout(placeholder)
            placeholder_layout.addWidget(QLabel(f"{name} Page - Coming Soon"))
            placeholder_layout.setAlignment(Qt.AlignCenter)
            self.stacked_widget.addWidget(placeholder)

        # Connect sidebar selection to stacked widget
        self.sidebar.currentRowChanged.connect(self.stacked_widget.setCurrentIndex)

        # Select first item by default
        self.sidebar.setCurrentRow(0)