# src/sentinelx/gui/pages/base_data_page.py
"""Base class for data-driven pages (Processes, Network, Files) — plan Task 5."""
from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QTableView,
    QLineEdit,
    QPushButton,
    QLabel,
)
from PySide6.QtCore import Qt

from sentinelx.gui.bridge import SentinelBridge
from sentinelx.gui.widgets.data_table import DataTableModel


class DataPage(QWidget):
    """A page with a search box, refresh button, and a table view."""

    def __init__(self, bridge: SentinelBridge, title: str, columns: list):
        super().__init__()
        self.bridge = bridge
        self.columns = columns
        self._setup_ui(title)

    def _setup_ui(self, title: str):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(12)

        # Header with title, search, and refresh
        header_layout = QHBoxLayout()

        title_label = QLabel(title)
        title_label.setObjectName("PageTitle")
        header_layout.addWidget(title_label)

        header_layout.addStretch()

        self.search_box = QLineEdit()
        self.search_box.setPlaceholderText("Search...")
        self.search_box.setFixedWidth(300)
        self.search_box.textChanged.connect(self._on_search)
        header_layout.addWidget(self.search_box)

        self.refresh_button = QPushButton("Refresh")
        self.refresh_button.setFixedWidth(100)
        self.refresh_button.clicked.connect(self._on_refresh)
        header_layout.addWidget(self.refresh_button)

        layout.addLayout(header_layout)

        # Table
        self.table = QTableView()
        self.model = DataTableModel(self.columns)
        self.table.setModel(self.model)
        self.table.setSelectionBehavior(QTableView.SelectRows)
        self.table.setAlternatingRowColors(True)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.verticalHeader().setVisible(False)
        layout.addWidget(self.table, 1)

    def _on_search(self, text: str):
        # TODO: Implement filter proxy model
        pass

    def _on_refresh(self):
        # Override in subclasses
        pass
