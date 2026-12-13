"""Anomalies page with table view and persistent explanation panel."""
import asyncio
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTableView,
    QComboBox, QPushButton, QSplitter, QToolBar
)
from PySide6.QtCore import Qt
from sentinelx.gui.bridge import SentinelBridge
from sentinelx.gui.widgets.anomaly_table import AnomalyTableModel
from sentinelx.gui.widgets.explanation_panel import ExplanationPanel

class AnomaliesPage(QWidget):
    """Page showing detected security anomalies and their AI explanations."""

    def __init__(self, bridge: SentinelBridge):
        super().__init__()
        self.bridge = bridge
        self._setup_ui()
        self._connect_bridge()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(12)

        # Toolbar
        toolbar = QToolBar()
        toolbar.setMovable(False)

        self.severity_filter = QComboBox()
        self.severity_filter.addItems(["All", "Critical", "High", "Medium", "Low"])
        self.severity_filter.currentTextChanged.connect(self._filter_changed)
        toolbar.addWidget(self.severity_filter)

        toolbar.addSeparator()

        clear_btn = QPushButton("Clear List")
        clear_btn.clicked.connect(self._clear_list)
        toolbar.addWidget(clear_btn)

        export_btn = QPushButton("Export CSV")
        export_btn.clicked.connect(self._export_csv)
        toolbar.addWidget(export_btn)

        layout.addWidget(toolbar)

        # Splitter for table + explanation panel
        splitter = QSplitter(Qt.Vertical)

        # Table view
        self.table = QTableView()
        self.model = AnomalyTableModel()
        self.table.setModel(self.model)
        self.table.setSelectionBehavior(QTableView.SelectRows)
        self.table.setSelectionMode(QTableView.SingleSelection)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.verticalHeader().setVisible(False)
        self.table.setAlternatingRowColors(True)
        self.table.selectionModel().selectionChanged.connect(self._on_selection_changed)
        splitter.addWidget(self.table)

        # Explanation panel
        self.explanation_panel = ExplanationPanel()
        self.explanation_panel.refresh_button.clicked.connect(self._re_explain)
        splitter.addWidget(self.explanation_panel)

        splitter.setSizes([400, 300])
        layout.addWidget(splitter, 1)

    def _connect_bridge(self):
        self.bridge.anomaly_detected.connect(self._on_anomaly_detected)
        self.bridge.explanation_ready.connect(self._on_explanation_ready)

    def _on_anomaly_detected(self, anomaly: dict):
        self.model.add_anomaly(anomaly)

    def _on_explanation_ready(self, explanation: str):
        self.explanation_panel.set_explanation(explanation)
        self.explanation_panel.set_loading(False)

    def _on_selection_changed(self, selected, deselected):
        indexes = selected.indexes()
        if indexes:
            row = indexes[0].row()
            anomaly = self.model.get_anomaly(row)
            self.explanation_panel.set_current_anomaly(anomaly)
            self.explanation_panel.set_loading(True)
            # Build prompt for AI
            prompt = f"Explain this security anomaly: {anomaly.get('type', '')} in {anomaly.get('process', '')}. Details: {anomaly.get('description', '')}"
            future = asyncio.run_coroutine_threadsafe(self.bridge.query_ai(prompt), self.bridge._asyncio_loop)
            # Fire-and-forget: explanation will come via explanation_ready signal on GUI thread

    def _filter_changed(self, text: str):
        # TODO: Implement filtering proxy model
        pass

    def _clear_list(self):
        self.model.clear()

    def _export_csv(self):
        # TODO: Implement CSV export
        pass

    def _re_explain(self):
        anomaly = self.explanation_panel.get_current_anomaly()
        if anomaly:
            self.explanation_panel.set_loading(True)
            prompt = f"Explain this security anomaly: {anomaly.get('type', '')} in {anomaly.get('process', '')}. Details: {anomaly.get('description', '')}"
            asyncio.run_coroutine_threadsafe(self.bridge.query_ai(prompt), self.bridge._asyncio_loop)
            # Fire-and-forget: explanation will come via explanation_ready signal on GUI thread
