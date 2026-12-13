# src/sentinelx/gui/pages/settings.py
"""Settings dialog for configuring LLM provider, API keys, and monitoring options — plan Task 6."""
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QFormLayout, QComboBox,
    QLineEdit, QSpinBox, QDialogButtonBox, QGroupBox,
    QLabel, QCheckBox
)
from PySide6.QtCore import Qt
from sentinelx.gui.bridge import SentinelBridge
from sentinelx.config import LLMProvider


class SettingsDialog(QDialog):
    def __init__(self, bridge: SentinelBridge):
        super().__init__()
        self.bridge = bridge
        self.setWindowTitle("Settings")
        self.setModal(True)
        self.resize(500, 500)
        self._setup_ui()
        self._load_current_config()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(16)

        # LLM Provider Group
        llm_group = QGroupBox("LLM Provider")
        llm_layout = QFormLayout(llm_group)

        self.llm_provider_combo = QComboBox()
        self.llm_provider_combo.addItems(["None", "Ollama (local)", "OpenAI", "Anthropic"])
        self.llm_provider_combo.currentTextChanged.connect(self._on_provider_changed)
        llm_layout.addRow("Provider:", self.llm_provider_combo)

        self.api_key_input = QLineEdit()
        self.api_key_input.setEchoMode(QLineEdit.Password)
        self.api_key_input.setPlaceholderText("API key (if required)")
        llm_layout.addRow("API Key:", self.api_key_input)

        self.model_combo = QComboBox()
        llm_layout.addRow("Model:", self.model_combo)

        layout.addWidget(llm_group)

        # Monitoring Options Group
        monitor_group = QGroupBox("Monitoring Options")
        monitor_layout = QFormLayout(monitor_group)

        self.etw_path_input = QLineEdit()
        self.etw_path_input.setPlaceholderText("Path to ETW/Sysmon binary (optional)")
        monitor_layout.addRow("ETW Path:", self.etw_path_input)

        self.poll_interval_spin = QSpinBox()
        self.poll_interval_spin.setRange(1, 60)
        self.poll_interval_spin.setSuffix(" seconds")
        self.poll_interval_spin.setValue(2)
        monitor_layout.addRow("Poll Interval:", self.poll_interval_spin)

        self.auto_start_check = QCheckBox("Start monitoring on launch")
        monitor_layout.addRow(self.auto_start_check)

        layout.addWidget(monitor_group)

        # Buttons
        buttons = QDialogButtonBox(
            QDialogButtonBox.Save | QDialogButtonBox.Cancel | QDialogButtonBox.Reset
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        buttons.button(QDialogButtonBox.Reset).clicked.connect(self._reset_config)
        layout.addWidget(buttons)

    def accept(self):
        config = {
            "provider": self.llm_provider_combo.currentText(),
            "api_key": self.api_key_input.text(),
            "model": self.model_combo.currentText(),
            "etw_path": self.etw_path_input.text(),
            "poll_interval": self.poll_interval_spin.value(),
            "auto_start": self.auto_start_check.isChecked(),
        }
        if hasattr(self.bridge, "save_config"):
            self.bridge.save_config(config)
        super().accept()

    def _on_provider_changed(self, text: str):
        provider_models = {
            "Ollama (local)": ["llama3.2", "mistral", "codellama", "phi3"],
            "OpenAI": ["gpt-4o", "gpt-4o-mini", "gpt-3.5-turbo"],
            "Anthropic": ["claude-3-5-sonnet", "claude-3-5-haiku", "claude-3-opus"],
            "None": [],
        }
        self.model_combo.clear()
        self.model_combo.addItems(provider_models.get(text, []))
        self.api_key_input.setEnabled(text not in ["None", "Ollama (local)"])

    def _load_current_config(self):
        pass

    def _reset_config(self):
        self.llm_provider_combo.setCurrentIndex(0)
        self.api_key_input.clear()
        self.poll_interval_spin.setValue(2)
        self.auto_start_check.setChecked(False)
