"""Explanation panel showing AI-powered threat explanations as Markdown."""
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QTextBrowser, QPushButton, QHBoxLayout, QLabel
)
from PySide6.QtCore import Qt

class ExplanationPanel(QWidget):
    """Persistent explanation panel with Markdown viewer and copy/re-explain."""

    def __init__(self):
        super().__init__()
        self._setup_ui()
        self._current_anomaly = None

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(8)

        # Header
        header_layout = QHBoxLayout()
        title = QLabel("Threat Explanation")
        title.setObjectName("PanelTitle")
        header_layout.addWidget(title)
        header_layout.addStretch()

        self.copy_button = QPushButton("Copy")
        self.copy_button.setFixedWidth(80)
        self.copy_button.clicked.connect(self._copy_explanation)
        header_layout.addWidget(self.copy_button)

        self.refresh_button = QPushButton("Re-explain")
        self.refresh_button.setFixedWidth(100)
        header_layout.addWidget(self.refresh_button)

        layout.addLayout(header_layout)

        # Markdown viewer
        self.browser = QTextBrowser()
        self.browser.setOpenExternalLinks(False)
        self.browser.setMarkdown("Select an anomaly to see AI-powered explanation.")
        self.browser.setObjectName("ExplanationBrowser")
        layout.addWidget(self.browser, 1)

    def set_explanation(self, text: str):
        self.browser.setMarkdown(text)

    def set_loading(self, loading: bool):
        if loading:
            self.browser.setMarkdown("*Loading explanation...*")
        self.refresh_button.setEnabled(not loading)

    def _copy_explanation(self):
        from PySide6.QtWidgets import QApplication
        QApplication.clipboard().setText(self.browser.toPlainText())

    def get_current_anomaly(self):
        return self._current_anomaly

    def set_current_anomaly(self, anomaly: dict):
        self._current_anomaly = anomaly
