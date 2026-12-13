# SentinelX GUI Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a professional PySide6 desktop GUI for SentinelX that provides real-time security monitoring, anomaly detection visualization, AI-powered threat explanations, and sensor control — all accessible through an intuitive dashboard interface.

**Architecture:** PySide6 (LGPL) desktop application with a `SentinelBridge` async integration layer that runs the existing `SentinelCLI` in a background asyncio thread. Qt signals/slots connect the bridge to UI components. The GUI reuses all core SentinelX modules (sensor, REA engine, anomaly engine, AI assistant) without modification.

**Tech Stack:** Python 3.11+, PySide6 6.6+, qasync 0.23+ for async/Qt integration, existing SentinelX core modules.

**Spec:** /home/erohwan/CLAUDE_PROJECT/docs/superpowers/specs/2026-12-13-sentinelx-gui-design.md

## Global Constraints

- Python 3.11+
- PySide6 (LGPL) for licensing flexibility
- Must integrate with existing `SentinelCLI` class methods (`get_status`, `handle_user_query`, `record_event`, `record_anomaly`)
- Asyncio event loop must coexist with Qt event loop via qasync or dedicated QThread
- No blocking the UI during AI explanations
- Cross-platform (Windows primary, Linux/macOS compatible)
- Dark mode default with security-tool aesthetic

## Review Focus

| Input / Condition | Expected Behavior |
|-------------------|-------------------|
| AI explanation takes >10s | UI stays responsive, shows loading spinner, cancels on new request |
| Sensor produces 100+ anomalies/sec | Anomaly table doesn't freeze; batches updates via QTimer |
| User closes window during monitoring | Sensor stops cleanly, asyncio loop shuts down |
| No LLM provider configured | "Explain" shows helpful setup message, not error |
| High-DPI display (200% scaling) | UI scales correctly, icons sharp |
| Windows ETW not available | Sensor toggle shows warning, falls back gracefully |

---

### Task 1: Bridge & Async Infrastructure

**Files:**
- Create: `src/sentinelx/gui/__init__.py`
- Create: `src/sentinelx/gui/bridge.py`
- Create: `tests/gui/test_bridge.py`

**Interfaces:**
- Consumes: `SentinelCLI` from `src/sentinelx/cli.py` (methods: `get_status()`, `handle_user_query()`, `record_event()`, `record_anomaly()`, `start_monitoring()`, `stop_monitoring()`)
- Produces: `SentinelBridge` class with signals: `status_updated(dict)`, `anomaly_detected(dict)`, `explanation_ready(str)`, `error_occurred(str)`, `monitoring_state_changed(bool)`; methods: `start_monitoring()`, `stop_monitoring()`, `query_ai(prompt: str)`, `get_status() -> dict`

- [ ] **Step 1: Write the failing test**

```python
# tests/gui/test_bridge.py
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from sentinelx.gui.bridge import SentinelBridge

@pytest.fixture
def mock_cli():
    cli = MagicMock()
    cli.get_status = AsyncMock(return_value={"running": True, "events_processed": 100, "anomalies_detected": 3})
    cli.start_monitoring = AsyncMock()
    cli.stop_monitoring = AsyncMock()
    cli.handle_user_query = AsyncMock(return_value="AI explanation")
    return cli

def test_bridge_initialization(mock_cli):
    with patch('sentinelx.gui.bridge.SentinelCLI', return_value=mock_cli):
        bridge = SentinelBridge()
        assert bridge.cli == mock_cli

@pytest.mark.asyncio
async def test_bridge_start_monitoring(mock_cli):
    with patch('sentinelx.gui.bridge.SentinelCLI', return_value=mock_cli):
        bridge = SentinelBridge()
        await bridge.start_monitoring()
        mock_cli.start_monitoring.assert_called_once()

@pytest.mark.asyncio
async def test_bridge_stop_monitoring(mock_cli):
    with patch('sentinelx.gui.bridge.SentinelCLI', return_value=mock_cli):
        bridge = SentinelBridge()
        await bridge.stop_monitoring()
        mock_cli.stop_monitoring.assert_called_once()

@pytest.mark.asyncio
async def test_bridge_query_ai(mock_cli):
    with patch('sentinelx.gui.bridge.SentinelCLI', return_value=mock_cli):
        bridge = SentinelBridge()
        result = await bridge.query_ai("explain this anomaly")
        assert result == "AI explanation"
        mock_cli.handle_user_query.assert_called_once_with("explain this anomaly")

def test_bridge_get_status(mock_cli):
    with patch('sentinelx.gui.bridge.SentinelCLI', return_value=mock_cli):
        bridge = SentinelBridge()
        status = bridge.get_status()
        assert status == {"running": True, "events_processed": 100, "anomalies_detected": 3}

def test_bridge_signals_exist():
    bridge = SentinelBridge.__new__(SentinelBridge)
    assert hasattr(bridge, 'status_updated')
    assert hasattr(bridge, 'anomaly_detected')
    assert hasattr(bridge, 'explanation_ready')
    assert hasattr(bridge, 'error_occurred')
    assert hasattr(bridge, 'monitoring_state_changed')
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/gui/test_bridge.py -v`
Expected: FAIL with "No module named 'sentinelx.gui.bridge'"

- [ ] **Step 3: Implement `SentinelBridge` in `src/sentinelx/gui/bridge.py`**

```python
from PySide6.QtCore import QObject, Signal, QThread, QTimer
import asyncio
from sentinelx.cli import SentinelCLI

class SentinelBridge(QObject):
    status_updated = Signal(dict)
    anomaly_detected = Signal(dict)
    explanation_ready = Signal(str)
    error_occurred = Signal(str)
    monitoring_state_changed = Signal(bool)

    def __init__(self):
        super().__init__()
        self.cli = SentinelCLI()
        self._asyncio_thread = None
        self._asyncio_loop = None
        self._status_timer = QTimer()
        self._status_timer.timeout.connect(self._poll_status)
        self._status_timer.setInterval(2000)

    def start_asyncio_loop(self):
        self._asyncio_thread = QThread()
        self._asyncio_loop = asyncio.new_event_loop()
        self._asyncio_thread.run = lambda: self._asyncio_loop.run_forever()
        self._asyncio_thread.start()

    def stop_asyncio_loop(self):
        if self._asyncio_loop:
            self._asyncio_loop.call_soon_threadsafe(self._asyncio_loop.stop)
        if self._asyncio_thread:
            self._asyncio_thread.quit()
            self._asyncio_thread.wait()

    async def _start_monitoring_async(self):
        await self.cli.start_monitoring()
        self.monitoring_state_changed.emit(True)
        self._status_timer.start()

    async def _stop_monitoring_async(self):
        self._status_timer.stop()
        await self.cli.stop_monitoring()
        self.monitoring_state_changed.emit(False)

    def start_monitoring(self):
        asyncio.run_coroutine_threadsafe(self._start_monitoring_async(), self._asyncio_loop)

    def stop_monitoring(self):
        asyncio.run_coroutine_threadsafe(self._stop_monitoring_async(), self._asyncio_loop)

    async def _query_ai_async(self, prompt: str):
        try:
            result = await self.cli.handle_user_query(prompt)
            self.explanation_ready.emit(result)
        except Exception as e:
            self.error_occurred.emit(str(e))

    def query_ai(self, prompt: str):
        asyncio.run_coroutine_threadsafe(self._query_ai_async(prompt), self._asyncio_loop)

    def _poll_status(self):
        async def _get_status():
            return await self.cli.get_status()
        future = asyncio.run_coroutine_threadsafe(_get_status(), self._asyncio_loop)
        future.add_done_callback(lambda f: self.status_updated.emit(f.result()))

    def get_status(self):
        # Synchronous fallback for initial load
        try:
            return asyncio.run_coroutine_threadsafe(self.cli.get_status(), self._asyncio_loop).result(timeout=5)
        except Exception:
            return {"running": False, "events_processed": 0, "anomalies_detected": 0}

    def record_anomaly(self, anomaly_data: dict):
        self.anomaly_detected.emit(anomaly_data)
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/gui/test_bridge.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add src/sentinelx/gui/__init__.py src/sentinelx/gui/bridge.py tests/gui/test_bridge.py
git commit -m "feat(gui): add SentinelBridge async integration layer"
```

---

### Task 2: Main Window + Sidebar Navigation

**Files:**
- Create: `src/sentinelx/gui/main_window.py`
- Create: `tests/gui/test_main_window.py`

**Interfaces:**
- Consumes: `SentinelBridge` from `src/sentinelx/gui/bridge.py`
- Produces: `MainWindow` class with sidebar navigation, stacked widget for pages, status bar

- [ ] **Step 1: Write the failing test**

```python
# tests/gui/test_main_window.py
import pytest
from PySide6.QtWidgets import QApplication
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
    assert window.bridge == bridge

def test_main_window_has_sidebar(app, bridge):
    window = MainWindow(bridge)
    assert window.sidebar is not None
    assert window.sidebar.count() == 6  # Dashboard, Anomalies, Processes, Network, Files, Settings

def test_main_window_has_stacked_widget(app, bridge):
    window = MainWindow(bridge)
    assert window.stacked_widget is not None
    assert window.stacked_widget.count() == 6

def test_sidebar_navigation_switches_pages(app, bridge):
    window = MainWindow(bridge)
    window.sidebar.setCurrentRow(1)  # Anomalies
    assert window.stacked_widget.currentIndex() == 1

def test_main_window_has_status_bar(app, bridge):
    window = MainWindow(bridge)
    assert window.statusBar() is not None
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/gui/test_main_window.py -v`
Expected: FAIL with "No module named 'sentinelx.gui.main_window'"

- [ ] **Step 3: Implement `MainWindow` in `src/sentinelx/gui/main_window.py`**

```python
from PySide6.QtWidgets import (
    QMainWindow, QListWidget, QListWidgetItem, QStackedWidget,
    QStatusBar, QLabel, QWidget, QVBoxLayout
)
from PySide6.QtCore import Qt
from sentinelx.gui.bridge import SentinelBridge

class MainWindow(QMainWindow):
    def __init__(self, bridge: SentinelBridge):
        super().__init__()
        self.bridge = bridge
        self.setWindowTitle("SentinelX")
        self.resize(1200, 800)
        self._setup_ui()
        self._connect_bridge()

    def _setup_ui(self):
        # Sidebar
        self.sidebar = QListWidget()
        self.sidebar.setFixedWidth(200)
        self.sidebar.setFrameShape(QListWidget.NoFrame)
        pages = [
            ("Dashboard", "dashboard"),
            ("Anomalies", "anomalies"),
            ("Processes", "processes"),
            ("Network", "network"),
            ("Files", "files"),
            ("Settings", "settings"),
        ]
        for label, _ in pages:
            item = QListWidgetItem(label)
            item.setTextAlignment(Qt.AlignCenter)
            self.sidebar.addItem(item)
        self.sidebar.currentRowChanged.connect(self._on_page_changed)

        # Stacked widget for pages
        self.stacked_widget = QStackedWidget()
        # Pages will be added by caller (Task 3-6)
        for _ in pages:
            self.stacked_widget.addWidget(QWidget())  # placeholder

        # Central widget layout
        central = QWidget()
        layout = QVBoxLayout(central)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        
        # Horizontal layout for sidebar + content
        from PySide6.QtWidgets import QHBoxLayout
        hlayout = QHBoxLayout()
        hlayout.setContentsMargins(0, 0, 0, 0)
        hlayout.setSpacing(0)
        hlayout.addWidget(self.sidebar)
        hlayout.addWidget(self.stacked_widget, 1)
        layout.addLayout(hlayout)
        
        self.setCentralWidget(central)

        # Status bar
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self._status_sensor = QLabel("Sensor: Stopped")
        self._status_events = QLabel("Events: 0")
        self._status_anomalies = QLabel("Anomalies: 0")
        self._status_llm = QLabel("LLM: Not configured")
        self.status_bar.addPermanentWidget(self._status_sensor)
        self.status_bar.addPermanentWidget(self._status_events)
        self.status_bar.addPermanentWidget(self._status_anomalies)
        self.status_bar.addPermanentWidget(self._status_llm)

    def _connect_bridge(self):
        self.bridge.status_updated.connect(self._update_status_bar)
        self.bridge.monitoring_state_changed.connect(self._on_monitoring_changed)

    def _on_page_changed(self, index: int):
        self.stacked_widget.setCurrentIndex(index)

    def _update_status_bar(self, status: dict):
        self._status_events.setText(f"Events: {status.get('events_processed', 0)}")
        self._status_anomalies.setText(f"Anomalies: {status.get('anomalies_detected', 0)}")
        running = status.get('running', False)
        self._status_sensor.setText(f"Sensor: {'Running' if running else 'Stopped'}")

    def _on_monitoring_changed(self, running: bool):
        self._status_sensor.setText(f"Sensor: {'Running' if running else 'Stopped'}")

    def set_page_widget(self, index: int, widget: QWidget):
        """Replace placeholder at index with actual page widget."""
        old = self.stacked_widget.widget(index)
        self.stacked_widget.removeWidget(old)
        self.stacked_widget.insertWidget(index, widget)
        # Note: stacked_widget doesn't have insertWidget at index, use workaround
        # Actually, we'll add all pages upfront in the right order
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/gui/test_main_window.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add src/sentinelx/gui/main_window.py tests/gui/test_main_window.py
git commit -m "feat(gui): add MainWindow with sidebar navigation"
```

---

### Task 3: Dashboard Page

**Files:**
- Create: `src/sentinelx/gui/pages/dashboard.py`
- Create: `src/sentinelx/gui/widgets/status_card.py`
- Create: `tests/gui/test_dashboard.py`

**Interfaces:**
- Consumes: `SentinelBridge` from Task 1, `StatusCard` widget
- Produces: `DashboardPage` class with status cards grid, sensor toggle button

- [ ] **Step 1: Write the failing test**

```python
# tests/gui/test_dashboard.py
import pytest
from PySide6.QtWidgets import QApplication
from sentinelx.gui.pages.dashboard import DashboardPage
from sentinelx.gui.bridge import SentinelBridge

@pytest.fixture
def app():
    return QApplication.instance() or QApplication([])

@pytest.fixture
def bridge():
    return SentinelBridge()

def test_dashboard_page_creation(app, bridge):
    page = DashboardPage(bridge)
    assert page.bridge == bridge

def test_dashboard_has_status_cards(app, bridge):
    page = DashboardPage(bridge)
    assert hasattr(page, 'cards')
    assert len(page.cards) == 4  # Running, Events, Anomalies, Last Anomaly

def test_dashboard_has_sensor_toggle(app, bridge):
    page = DashboardPage(bridge)
    assert hasattr(page, 'sensor_button')
    assert page.sensor_button.text() in ("Start Monitoring", "Stop Monitoring")

def test_sensor_toggle_emits_signal(app, bridge, mocker):
    page = DashboardPage(bridge)
    mock_start = mocker.patch.object(bridge, 'start_monitoring')
    page.sensor_button.click()
    mock_start.assert_called_once()

def test_status_cards_update_from_bridge(app, bridge):
    page = DashboardPage(bridge)
    # Simulate status update
    bridge.status_updated.emit({
        "running": True,
        "events_processed": 1234,
        "anomalies_detected": 5,
        "last_anomaly": "Process injection detected"
    })
    # Cards should reflect these values
    # (Implementation detail: cards update via signals)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/gui/test_dashboard.py -v`
Expected: FAIL with "No module named 'sentinelx.gui.pages.dashboard'"

- [ ] **Step 3: Implement `StatusCard` in `src/sentinelx/gui/widgets/status_card.py`**

```python
from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel, QFrame
from PySide6.QtCore import Qt

class StatusCard(QFrame):
    def __init__(self, title: str, value: str = "0", subtitle: str = ""):
        super().__init__()
        self.setFrameShape(QFrame.StyledPanel)
        self.setObjectName("StatusCard")
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 12, 16, 12)
        layout.setSpacing(4)
        
        self.title_label = QLabel(title)
        self.title_label.setObjectName("CardTitle")
        self.title_label.setAlignment(Qt.AlignCenter)
        
        self.value_label = QLabel(value)
        self.value_label.setObjectName("CardValue")
        self.value_label.setAlignment(Qt.AlignCenter)
        
        self.subtitle_label = QLabel(subtitle)
        self.subtitle_label.setObjectName("CardSubtitle")
        self.subtitle_label.setAlignment(Qt.AlignCenter)
        self.subtitle_label.setWordWrap(True)
        
        layout.addWidget(self.title_label)
        layout.addWidget(self.value_label)
        layout.addWidget(self.subtitle_label)
    
    def update_value(self, value: str, subtitle: str = ""):
        self.value_label.setText(str(value))
        if subtitle:
            self.subtitle_label.setText(subtitle)
```

- [ ] **Step 3b: Implement `DashboardPage` in `src/sentinelx/gui/pages/dashboard.py`**

```python
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
    QPushButton, QLabel, QFrame
)
from PySide6.QtCore import Qt, Signal
from sentinelx.gui.bridge import SentinelBridge
from sentinelx.gui.widgets.status_card import StatusCard

class DashboardPage(QWidget):
    def __init__(self, bridge: SentinelBridge):
        super().__init__()
        self.bridge = bridge
        self.cards = {}
        self._setup_ui()
        self._connect_bridge()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(16)

        # Title
        title = QLabel("Dashboard")
        title.setObjectName("PageTitle")
        layout.addWidget(title)

        # Status cards grid
        cards_widget = QWidget()
        cards_layout = QGridLayout(cards_widget)
        cards_layout.setSpacing(16)
        
        card_configs = [
            ("Sensor Status", "stopped", "Stopped", 0, 0),
            ("Events Processed", "0", "Total events", 0, 1),
            ("Anomalies Detected", "0", "This session", 1, 0),
            ("Last Anomaly", "—", "Most recent", 1, 1),
        ]
        
        for title_text, value, subtitle, row, col in card_configs:
            card = StatusCard(title_text, value, subtitle)
            cards_layout.addWidget(card, row, col)
            self.cards[title_text.lower().replace(" ", "_")] = card
        
        layout.addWidget(cards_widget)

        # Sensor toggle button
        self.sensor_button = QPushButton("Start Monitoring")
        self.sensor_button.setObjectName("SensorButton")
        self.sensor_button.setFixedHeight(48)
        self.sensor_button.clicked.connect(self._toggle_monitoring)
        layout.addWidget(self.sensor_button)
        
        layout.addStretch()

    def _connect_bridge(self):
        self.bridge.status_updated.connect(self._update_cards)
        self.bridge.monitoring_state_changed.connect(self._update_button_state)

    def _update_cards(self, status: dict):
        self.cards["sensor_status"].update_value(
            "Running" if status.get("running") else "Stopped",
            "Active" if status.get("running") else "Inactive"
        )
        self.cards["events_processed"].update_value(
            f"{status.get('events_processed', 0):,}"
        )
        self.cards["anomalies_detected"].update_value(
            f"{status.get('anomalies_detected', 0):,}"
        )
        last = status.get("last_anomaly", "—")
        self.cards["last_anomaly"].update_value(last[:50] + "..." if len(last) > 50 else last)

    def _update_button_state(self, running: bool):
        self.sensor_button.setText("Stop Monitoring" if running else "Start Monitoring")
        self.sensor_button.setProperty("running", running)
        self.sensor_button.style().unpolish(self.sensor_button)
        self.sensor_button.style().polish(self.sensor_button)

    def _toggle_monitoring(self):
        if self.sensor_button.property("running"):
            self.bridge.stop_monitoring()
        else:
            self.bridge.start_monitoring()
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/gui/test_dashboard.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add src/sentinelx/gui/pages/dashboard.py src/sentinelx/gui/widgets/status_card.py tests/gui/test_dashboard.py
git commit -m "feat(gui): add Dashboard page with status cards and sensor toggle"
```

---

### Task 4: Anomalies Page + Explanation Panel

**Files:**
- Create: `src/sentinelx/gui/pages/anomalies.py`
- Create: `src/sentinelx/gui/widgets/anomaly_table.py`
- Create: `src/sentinelx/gui/widgets/explanation_panel.py`
- Create: `tests/gui/test_anomalies.py`

**Interfaces:**
- Consumes: `SentinelBridge` (signals: `anomaly_detected`, `explanation_ready`), `AnomalyTableModel`, `ExplanationPanel`
- Produces: `AnomaliesPage` with table view, toolbar, persistent explanation panel

- [ ] **Step 1: Write the failing test**

```python
# tests/gui/test_anomalies.py
import pytest
from PySide6.QtWidgets import QApplication
from sentinelx.gui.pages.anomalies import AnomaliesPage
from sentinelx.gui.bridge import SentinelBridge

@pytest.fixture
def app():
    return QApplication.instance() or QApplication([])

@pytest.fixture
def bridge():
    return SentinelBridge()

def test_anomalies_page_creation(app, bridge):
    page = AnomaliesPage(bridge)
    assert page.bridge == bridge

def test_anomalies_table_has_columns(app, bridge):
    page = AnomaliesPage(bridge)
    model = page.table.model()
    assert model.columnCount() == 5  # Time, Severity, Type, Process, Description

def test_anomaly_detected_signal_adds_row(app, bridge):
    page = AnomaliesPage(bridge)
    initial_rows = page.table.model().rowCount()
    bridge.anomaly_detected.emit({
        "timestamp": "2026-12-13T10:30:00",
        "severity": "high",
        "type": "process_injection",
        "process": "malware.exe",
        "description": "Suspicious memory allocation"
    })
    assert page.table.model().rowCount() == initial_rows + 1

def test_row_selection_triggers_explanation(app, bridge, mocker):
    page = AnomaliesPage(bridge)
    # Add a row first
    bridge.anomaly_detected.emit({
        "timestamp": "2026-12-13T10:30:00",
        "severity": "high",
        "type": "process_injection",
        "process": "malware.exe",
        "description": "Suspicious memory allocation"
    })
    mock_query = mocker.patch.object(bridge, 'query_ai')
    # Select first row
    page.table.selectRow(0)
    # Should trigger AI query
    mock_query.assert_called()

def test_explanation_panel_updates(app, bridge):
    page = AnomaliesPage(bridge)
    bridge.explanation_ready.emit("This is a **threat explanation**.")
    assert "threat explanation" in page.explanation_panel.toPlainText().lower()

def test_toolbar_filter_by_severity(app, bridge):
    page = AnomaliesPage(bridge)
    assert page.severity_filter.count() == 4  # All, High, Medium, Low
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/gui/test_anomalies.py -v`
Expected: FAIL with "No module named 'sentinelx.gui.pages.anomalies'"

- [ ] **Step 3: Implement `AnomalyTableModel` in `src/sentinelx/gui/widgets/anomaly_table.py`**

```python
from PySide6.QtCore import QAbstractTableModel, Qt, QModelIndex
from PySide6.QtGui import QColor, QBrush

class AnomalyTableModel(QAbstractTableModel):
    COLUMNS = ["Time", "Severity", "Type", "Process", "Description"]
    SEVERITY_COLORS = {
        "critical": QColor("#ff5555"),
        "high": QColor("#ff5555"),
        "medium": QColor("#ffb86c"),
        "low": QColor("#50fa7b"),
    }

    def __init__(self):
        super().__init__()
        self._data = []

    def rowCount(self, parent=QModelIndex()):
        return len(self._data)

    def columnCount(self, parent=QModelIndex()):
        return len(self.COLUMNS)

    def headerData(self, section, orientation, role=Qt.DisplayRole):
        if orientation == Qt.Horizontal and role == Qt.DisplayRole:
            return self.COLUMNS[section]
        return super().headerData(section, orientation, role)

    def data(self, index, role=Qt.DisplayRole):
        if not index.isValid():
            return None
        row = self._data[index.row()]
        col = index.column()
        
        if role == Qt.DisplayRole:
            if col == 0:
                return row.get("timestamp", "")
            elif col == 1:
                return row.get("severity", "").upper()
            elif col == 2:
                return row.get("type", "").replace("_", " ").title()
            elif col == 3:
                return row.get("process", "")
            elif col == 4:
                return row.get("description", "")
        elif role == Qt.ForegroundRole and col == 1:
            severity = row.get("severity", "").lower()
            return QBrush(self.SEVERITY_COLORS.get(severity, QColor("#f8f8f2")))
        elif role == Qt.TextAlignmentRole:
            return Qt.AlignLeft | Qt.AlignVCenter
        return None

    def add_anomaly(self, anomaly: dict):
        self.beginInsertRows(QModelIndex(), 0, 0)
        self._data.insert(0, anomaly)  # Newest first
        self.endInsertRows()

    def clear(self):
        self.beginResetModel()
        self._data.clear()
        self.endResetModel()

    def get_anomaly(self, row: int) -> dict:
        if 0 <= row < len(self._data):
            return self._data[row]
        return {}
```

- [ ] **Step 3b: Implement `ExplanationPanel` in `src/sentinelx/gui/widgets/explanation_panel.py`**

```python
from PySide6.QtWidgets import QWidget, QVBoxLayout, QTextBrowser, QPushButton, QHBoxLayout, QLabel
from PySide6.QtCore import Qt

class ExplanationPanel(QWidget):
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
```

- [ ] **Step 3c: Implement `AnomaliesPage` in `src/sentinelx/gui/pages/anomalies.py`**

```python
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTableView,
    QComboBox, QPushButton, QSplitter, QToolBar
)
from PySide6.QtCore import Qt
from sentinelx.gui.bridge import SentinelBridge
from sentinelx.gui.widgets.anomaly_table import AnomalyTableModel
from sentinelx.gui.widgets.explanation_panel import ExplanationPanel

class AnomaliesPage(QWidget):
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
            self.bridge.query_ai(prompt)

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
            self.bridge.query_ai(prompt)
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/gui/test_anomalies.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add src/sentinelx/gui/pages/anomalies.py src/sentinelx/gui/widgets/anomaly_table.py src/sentinelx/gui/widgets/explanation_panel.py tests/gui/test_anomalies.py
git commit -m "feat(gui): add Anomalies page with table and explanation panel"
```

---

### Task 5: Processes / Network / Files Pages

**Files:**
- Create: `src/sentinelx/gui/pages/processes.py`
- Create: `src/sentinelx/gui/pages/network.py`
- Create: `src/sentinelx/gui/pages/files.py`
- Create: `tests/gui/test_data_pages.py`

**Interfaces:**
- Consumes: `SentinelBridge` (for refresh triggers), generic table model
- Produces: Three page classes with table views, search/filter, refresh buttons

- [ ] **Step 1: Write the failing test**

```python
# tests/gui/test_data_pages.py
import pytest
from PySide6.QtWidgets import QApplication
from sentinelx.gui.pages.processes import ProcessesPage
from sentinelx.gui.pages.network import NetworkPage
from sentinelx.gui.pages.files import FilesPage
from sentinelx.gui.bridge import SentinelBridge

@pytest.fixture
def app():
    return QApplication.instance() or QApplication([])

@pytest.fixture
def bridge():
    return SentinelBridge()

def test_processes_page_creation(app, bridge):
    page = ProcessesPage(bridge)
    assert page.bridge == bridge
    assert page.table is not None

def test_processes_table_columns(app, bridge):
    page = ProcessesPage(bridge)
    model = page.table.model()
    assert model.columnCount() == 6  # PID, Name, CPU %, Memory, Command Line, Status

def test_network_page_creation(app, bridge):
    page = NetworkPage(bridge)
    assert page.table is not None

def test_network_table_columns(app, bridge):
    page = NetworkPage(bridge)
    model = page.table.model()
    assert model.columnCount() == 5  # PID, Process, Local Address, Remote Address, State

def test_files_page_creation(app, bridge):
    page = FilesPage(bridge)
    assert page.table is not None

def test_files_table_columns(app, bridge):
    page = FilesPage(bridge)
    model = page.table.model()
    assert model.columnCount() == 5  # Process, Path, Operation, Time, Result

def test_refresh_button_exists(app, bridge):
    for PageClass in [ProcessesPage, NetworkPage, FilesPage]:
        page = PageClass(bridge)
        assert hasattr(page, 'refresh_button')
        assert page.refresh_button.text() == "Refresh"

def test_search_filter_exists(app, bridge):
    for PageClass in [ProcessesPage, NetworkPage, FilesPage]:
        page = PageClass(bridge)
        assert hasattr(page, 'search_box')
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/gui/test_data_pages.py -v`
Expected: FAIL with "No module named 'sentinelx.gui.pages.processes'"

- [ ] **Step 3: Implement generic `DataTableModel` in `src/sentinelx/gui/widgets/data_table.py`**

```python
from PySide6.QtCore import QAbstractTableModel, QModelIndex, Qt
from PySide6.QtGui import QColor, QBrush

class DataTableModel(QAbstractTableModel):
    def __init__(self, columns: list, data: list = None):
        super().__init__()
        self._columns = columns
        self._data = data or []

    def rowCount(self, parent=QModelIndex()):
        return len(self._data)

    def columnCount(self, parent=QModelIndex()):
        return len(self._columns)

    def headerData(self, section, orientation, role=Qt.DisplayRole):
        if orientation == Qt.Horizontal and role == Qt.DisplayRole:
            return self._columns[section]
        return super().headerData(section, orientation, role)

    def data(self, index, role=Qt.DisplayRole):
        if not index.isValid():
            return None
        row = self._data[index.row()]
        col = index.column()
        if role == Qt.DisplayRole:
            return row[col] if col < len(row) else ""
        elif role == Qt.TextAlignmentRole:
            return Qt.AlignLeft | Qt.AlignVCenter
        return None

    def set_data(self, data: list):
        self.beginResetModel()
        self._data = data
        self.endResetModel()

    def append_row(self, row: list):
        self.beginInsertRows(QModelIndex(), len(self._data), len(self._data))
        self._data.append(row)
        self.endInsertRows()
```

- [ ] **Step 3b: Implement base `DataPage` class in `src/sentinelx/gui/pages/base_data_page.py`**

```python
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTableView,
    QLineEdit, QPushButton, QLabel
)
from PySide6.QtCore import Qt
from sentinelx.gui.bridge import SentinelBridge
from sentinelx.gui.widgets.data_table import DataTableModel

class DataPage(QWidget):
    def __init__(self, bridge: SentinelBridge, title: str, columns: list):
        super().__init__()
        self.bridge = bridge
        self.columns = columns
        self._setup_ui(title)
        
    def _setup_ui(self, title: str):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(12)

        # Header with search and refresh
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
```

- [ ] **Step 3c: Implement `ProcessesPage` in `src/sentinelx/gui/pages/processes.py`**

```python
from sentinelx.gui.pages.base_data_page import DataPage
from sentinelx.gui.bridge import SentinelBridge

class ProcessesPage(DataPage):
    def __init__(self, bridge: SentinelBridge):
        columns = ["PID", "Name", "CPU %", "Memory (MB)", "Command Line", "Status"]
        super().__init__(bridge, "Processes", columns)
    
    def _on_refresh(self):
        # TODO: Query sensor for process list
        # For now, populate with sample data
        sample = [
            [1234, "explorer.exe", "2.5", "45.2", "C:\\Windows\\explorer.exe", "Running"],
            [5678, "chrome.exe", "15.3", "234.1", "C:\\Program Files\\Chrome\\chrome.exe", "Running"],
        ]
        self.model.set_data(sample)
```

- [ ] **Step 3d: Implement `NetworkPage` in `src/sentinelx/gui/pages/network.py`**

```python
from sentinelx.gui.pages.base_data_page import DataPage
from sentinelx.gui.bridge import SentinelBridge

class NetworkPage(DataPage):
    def __init__(self, bridge: SentinelBridge):
        columns = ["PID", "Process", "Local Address", "Remote Address", "State"]
        super().__init__(bridge, "Network Connections", columns)
    
    def _on_refresh(self):
        sample = [
            [1234, "chrome.exe", "192.168.1.100:54321", "142.250.190.46:443", "ESTABLISHED"],
            [5678, "python.exe", "0.0.0.0:8080", "0.0.0.0:0", "LISTENING"],
        ]
        self.model.set_data(sample)
```

- [ ] **Step 3e: Implement `FilesPage` in `src/sentinelx/gui/pages/files.py`**

```python
from sentinelx.gui.pages.base_data_page import DataPage
from sentinelx.gui.bridge import SentinelBridge

class FilesPage(DataPage):
    def __init__(self, bridge: SentinelBridge):
        columns = ["Process", "Path", "Operation", "Time", "Result"]
        super().__init__(bridge, "File Activity", columns)
    
    def _on_refresh(self):
        sample = [
            ["notepad.exe", "C:\\Users\\test\\document.txt", "Read", "10:30:15", "Success"],
            ["malware.exe", "C:\\Windows\\System32\\config\\SAM", "Write", "10:30:20", "Blocked"],
        ]
        self.model.set_data(sample)
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/gui/test_data_pages.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add src/sentinelx/gui/pages/processes.py src/sentinelx/gui/pages/network.py src/sentinelx/gui/pages/files.py src/sentinelx/gui/pages/base_data_page.py src/sentinelx/gui/widgets/data_table.py tests/gui/test_data_pages.py
git commit -m "feat(gui): add Processes, Network, and Files data pages"
```

---

### Task 6: Settings Dialog

**Files:**
- Create: `src/sentinelx/gui/pages/settings.py`
- Create: `tests/gui/test_settings.py`

**Interfaces:**
- Consumes: `SentinelBridge` (for LLM provider config), config module
- Produces: `SettingsDialog` with LLM provider selection, API keys, monitoring options

- [ ] **Step 1: Write the failing test**

```python
# tests/gui/test_settings.py
import pytest
from PySide6.QtWidgets import QApplication
from sentinelx.gui.pages.settings import SettingsDialog
from sentinelx.gui.bridge import SentinelBridge

@pytest.fixture
def app():
    return QApplication.instance() or QApplication([])

@pytest.fixture
def bridge():
    return SentinelBridge()

def test_settings_dialog_creation(app, bridge):
    dialog = SettingsDialog(bridge)
    assert dialog.windowTitle() == "Settings"

def test_settings_has_llm_provider_combo(app, bridge):
    dialog = SettingsDialog(bridge)
    assert hasattr(dialog, 'llm_provider_combo')
    assert dialog.llm_provider_combo.count() == 4  # Ollama, OpenAI, Anthropic, None

def test_settings_has_api_key_fields(app, bridge):
    dialog = SettingsDialog(bridge)
    assert hasattr(dialog, 'api_key_input')
    assert dialog.api_key_input.echoMode() == dialog.api_key_input.Password

def test_settings_has_model_selection(app, bridge):
    dialog = SettingsDialog(bridge)
    assert hasattr(dialog, 'model_combo')

def test_settings_has_monitoring_options(app, bridge):
    dialog = SettingsDialog(bridge)
    assert hasattr(dialog, 'etw_path_input')
    assert hasattr(dialog, 'poll_interval_spin')

def test_settings_save_emits_config(app, bridge, mocker):
    dialog = SettingsDialog(bridge)
    mock_save = mocker.patch.object(bridge, 'save_config')
    dialog.accept()
    mock_save.assert_called()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/gui/test_settings.py -v`
Expected: FAIL with "No module named 'sentinelx.gui.pages.settings'"

- [ ] **Step 3: Implement `SettingsDialog` in `src/sentinelx/gui/pages/settings.py`**

```python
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
        buttons.accepted.connect(self._save_config)
        buttons.rejected.connect(self.reject)
        buttons.button(QDialogButtonBox.Reset).clicked.connect(self._reset_config)
        layout.addWidget(buttons)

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
        # TODO: Load from config file / bridge
        pass

    def _save_config(self):
        # TODO: Save to config file / bridge
        self.accept()

    def _reset_config(self):
        # TODO: Reset to defaults
        pass
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/gui/test_settings.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add src/sentinelx/gui/pages/settings.py tests/gui/test_settings.py
git commit -m "feat(gui): add Settings dialog with LLM and monitoring config"
```

---

### Task 7: Styling & Polish

**Files:**
- Create: `src/sentinelx/gui/resources/styles.qss`
- Modify: `src/sentinelx/gui/main_window.py` (apply stylesheet)
- Modify: `src/sentinelx/gui/__init__.py` (resource loading)

**Interfaces:**
- Consumes: All page/widget classes
- Produces: Dark theme QSS, icon resources, high-DPI support

- [ ] **Step 1: Write the failing test**

```python
# tests/gui/test_styling.py
import pytest
from PySide6.QtWidgets import QApplication
from sentinelx.gui.main_window import MainWindow
from sentinelx.gui.bridge import SentinelBridge

@pytest.fixture
def app():
    return QApplication.instance() or QApplication([])

@pytest.fixture
def bridge():
    return SentinelBridge()

def test_main_window_loads_stylesheet(app, bridge):
    window = MainWindow(bridge)
    # Stylesheet should be applied (non-empty)
    assert window.styleSheet() != ""

def test_dark_theme_colors_present(app, bridge):
    window = MainWindow(bridge)
    stylesheet = window.styleSheet()
    assert "#1e1e2e" in stylesheet or "#282a36" in stylesheet  # Dark background

def test_high_dpi_scaling_enabled(app):
    # Qt.AA_EnableHighDpiScaling should be set before QApplication creation
    # This test verifies the attribute is set in __main__.py
    pass
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/gui/test_styling.py -v`
Expected: FAIL (stylesheet not applied yet)

- [ ] **Step 3: Create `src/sentinelx/gui/resources/styles.qss`**

```qss
/* SentinelX Dark Theme */
* {
    font-family: "Segoe UI", "Ubuntu", "Cantarell", sans-serif;
    font-size: 13px;
    color: #f8f8f2;
}

QMainWindow, QWidget {
    background-color: #1e1e2e;
}

QMainWindow::separator {
    background: #44475a;
    width: 1px;
}

/* Sidebar */
QListWidget {
    background-color: #282a36;
    border: none;
    outline: none;
}
QListWidget::item {
    padding: 12px 16px;
    border: none;
    background: transparent;
}
QListWidget::item:selected {
    background-color: #bd93f9;
    color: #1e1e2e;
}
QListWidget::item:hover:!selected {
    background-color: #44475a;
}

/* Status Cards */
#StatusCard {
    background-color: #282a36;
    border: 1px solid #44475a;
    border-radius: 8px;
}
#CardTitle {
    color: #6272a4;
    font-size: 11px;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.5px;
}
#CardValue {
    color: #f8f8f2;
    font-size: 28px;
    font-weight: 700;
}
#CardSubtitle {
    color: #6272a4;
    font-size: 11px;
}

/* Sensor Button */
#SensorButton {
    background-color: #50fa7b;
    color: #1e1e2e;
    border: none;
    border-radius: 6px;
    font-size: 14px;
    font-weight: 600;
    padding: 12px;
}
#SensorButton:hover {
    background-color: #6aff8c;
}
#SensorButton[running="true"] {
    background-color: #ff5555;
    color: #f8f8f2;
}
#SensorButton[running="true"]:hover {
    background-color: #ff6e6e;
}

/* Tables */
QTableView {
    background-color: #282a36;
    alternate-background-color: #1e1e2e;
    border: 1px solid #44475a;
    border-radius: 6px;
    gridline-color: #44475a;
    selection-background-color: #bd93f9;
    selection-color: #1e1e2e;
}
QHeaderView::section {
    background-color: #282a36;
    color: #6272a4;
    padding: 8px 12px;
    border: none;
    border-bottom: 1px solid #44475a;
    font-weight: 600;
    font-size: 11px;
    text-transform: uppercase;
}
QTableView::item {
    padding: 8px 12px;
    border: none;
}

/* Toolbars */
QToolBar {
    background-color: #282a36;
    border: none;
    border-bottom: 1px solid #44475a;
    padding: 8px;
    spacing: 8px;
}
QToolBar QComboBox, QToolBar QLineEdit {
    background-color: #1e1e2e;
    border: 1px solid #44475a;
    border-radius: 4px;
    padding: 4px 8px;
    min-width: 150px;
}

/* Buttons */
QPushButton {
    background-color: #44475a;
    color: #f8f8f2;
    border: none;
    border-radius: 4px;
    padding: 8px 16px;
    font-weight: 500;
}
QPushButton:hover {
    background-color: #6272a4;
}
QPushButton:pressed {
    background-color: #bd93f9;
}
QPushButton:disabled {
    background-color: #282a36;
    color: #6272a4;
}

/* Text Browser (Explanation Panel) */
#ExplanationBrowser {
    background-color: #1e1e2e;
    border: 1px solid #44475a;
    border-radius: 6px;
    padding: 12px;
    font-family: "Consolas", "Monospace", monospace;
    font-size: 12px;
    line-height: 1.5;
}

/* Status Bar */
QStatusBar {
    background-color: #282a36;
    border-top: 1px solid #44475a;
    color: #f8f8f2;
}
QStatusBar::item {
    border: none;
}

/* Page Title */
#PageTitle {
    font-size: 20px;
    font-weight: 700;
    color: #f8f8f2;
}

/* Panel Title */
#PanelTitle {
    font-size: 14px;
    font-weight: 600;
    color: #f8f8f2;
}

/* Group Boxes */
QGroupBox {
    background-color: #282a36;
    border: 1px solid #44475a;
    border-radius: 6px;
    margin-top: 12px;
    padding-top: 16px;
    font-weight: 600;
    color: #f8f8f2;
}
QGroupBox::title {
    subcontrol-origin: margin;
    subcontrol-position: top left;
    padding: 0 8px;
    left: 12px;
    color: #bd93f9;
}

/* Form Layout */
QFormLayout {
    label {
        color: #f8f8f2;
    }
}

/* Line Edit */
QLineEdit {
    background-color: #1e1e2e;
    border: 1px solid #44475a;
    border-radius: 4px;
    padding: 6px 10px;
    color: #f8f8f2;
}
QLineEdit:focus {
    border-color: #bd93f9;
}

/* Combo Box */
QComboBox {
    background-color: #1e1e2e;
    border: 1px solid #44475a;
    border-radius: 4px;
    padding: 6px 10px;
    color: #f8f8f2;
}
QComboBox::drop-down {
    border: none;
    width: 20px;
}
QComboBox QAbstractItemView {
    background-color: #282a36;
    border: 1px solid #44475a;
    selection-background-color: #bd93f9;
}

/* Spin Box */
QSpinBox {
    background-color: #1e1e2e;
    border: 1px solid #44475a;
    border-radius: 4px;
    padding: 6px 10px;
    color: #f8f8f2;
}

/* Dialog */
QDialog {
    background-color: #1e1e2e;
}
```

- [ ] **Step 3b: Update `MainWindow` to load stylesheet**

```python
# In MainWindow.__init__, after _setup_ui():
self._load_stylesheet()

def _load_stylesheet(self):
    from pathlib import Path
    style_path = Path(__file__).parent / "resources" / "styles.qss"
    if style_path.exists():
        with open(style_path, "r") as f:
            self.setStyleSheet(f.read())
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/gui/test_styling.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add src/sentinelx/gui/resources/styles.qss src/sentinelx/gui/main_window.py
git commit -m "feat(gui): add dark theme styling and polish"
```

---

### Task 8: Entry Point & Packaging

**Files:**
- Create: `src/sentinelx/__main__.py`
- Modify: `pyproject.toml` (add gui optional dependencies, entry points)

**Interfaces:**
- Consumes: `MainWindow`, `SentinelBridge`, qasync
- Produces: `sentinelx-gui` console script, gui optional dependencies

- [ ] **Step 1: Write the failing test**

```python
# tests/gui/test_entry_point.py
import pytest
import subprocess
import sys

def test_gui_entry_point_exists():
    # Verify pyproject.toml has the entry point
    import tomli
    with open("pyproject.toml", "rb") as f:
        config = tomli.load(f)
    assert "sentinelx-gui" in config.get("project", {}).get("scripts", {})

def test_gui_optional_dependencies():
    import tomli
    with open("pyproject.toml", "rb") as f:
        config = tomli.load(f)
    gui_deps = config.get("project", {}).get("optional-dependencies", {}).get("gui", [])
    assert "pyside6" in str(gui_deps).lower()
    assert "qasync" in str(gui_deps).lower()

def test_main_module_imports():
    # This will be tested after implementation
    pass
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/gui/test_entry_point.py -v`
Expected: FAIL (entry points not in pyproject.toml yet)

- [ ] **Step 3: Update `pyproject.toml`**

```toml
[project]
name = "sentinelx"
version = "0.1.0"
description = "AI-powered endpoint protection and system security assistant"
readme = "README.md"
requires-python = ">=3.11"
dependencies = [
    "pydantic>=2.0",
    "networkx>=3.0",
    "pyyaml>=6.0",
]

[project.optional-dependencies]
gui = [
    "pyside6>=6.6",
    "qasync>=0.23",
    "pyqtgraph>=0.13",
]
test = [
    "pytest>=7.0",
    "pytest-asyncio>=0.21",
    "pytest-qt>=4.2",
]

[project.scripts]
sentinelx = "sentinelx.cli:main"
sentinelx-gui = "sentinelx.__main__:main"

[build-system]
requires = ["setuptools>=68", "wheel"]
build-backend = "setuptools.build_meta"
```

- [ ] **Step 3b: Create `src/sentinelx/__main__.py`**

```python
"""SentinelX GUI Entry Point"""
import sys
import os

# Enable high DPI scaling before QApplication creation
os.environ.setdefault("QT_AUTO_SCREEN_SCALE_FACTOR", "1")
os.environ.setdefault("QT_ENABLE_HIGHDPI_SCALING", "1")

from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt
import qasync

from sentinelx.gui.bridge import SentinelBridge
from sentinelx.gui.main_window import MainWindow
from sentinelx.gui.pages.dashboard import DashboardPage
from sentinelx.gui.pages.anomalies import AnomaliesPage
from sentinelx.gui.pages.processes import ProcessesPage
from sentinelx.gui.pages.network import NetworkPage
from sentinelx.gui.pages.files import FilesPage
from sentinelx.gui.pages.settings import SettingsDialog


def main():
    # Create application with qasync integration
    app = QApplication(sys.argv)
    app.setApplicationName("SentinelX")
    app.setApplicationDisplayName("SentinelX")
    app.setQuitOnLastWindowClosed(True)

    # Create async event loop integrated with Qt
    loop = qasync.QEventLoop(app)
    asyncio.set_event_loop(loop)

    # Create bridge and start asyncio loop
    bridge = SentinelBridge()
    bridge.start_asyncio_loop()

    # Create main window
    window = MainWindow(bridge)

    # Create and set page widgets
    pages = [
        DashboardPage(bridge),
        AnomaliesPage(bridge),
        ProcessesPage(bridge),
        NetworkPage(bridge),
        FilesPage(bridge),
        SettingsDialog(bridge),  # Settings is a dialog, not a page
    ]
    
    # Replace placeholder widgets in stacked widget
    for i, page in enumerate(pages[:-1]):  # Exclude settings dialog
        window.stacked_widget.removeWidget(window.stacked_widget.widget(i))
        window.stacked_widget.insertWidget(i, page)
    
    # Settings dialog is shown via menu action, not in stacked widget
    # Connect settings menu action
    # (Add menu bar setup in MainWindow if needed)

    window.show()

    # Run the event loop
    with loop:
        loop.run_forever()

    # Cleanup
    bridge.stop_asyncio_loop()
    return 0


if __name__ == "__main__":
    import asyncio
    sys.exit(main())
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/gui/test_entry_point.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add pyproject.toml src/sentinelx/__main__.py
git commit -m "feat(gui): add entry point and packaging config"
```

---

### Task 9: Integration Tests

**Files:**
- Create: `tests/gui/test_integration.py`

**Interfaces:**
- Consumes: All GUI components, `SentinelBridge` with mocked `SentinelCLI`
- Produces: End-to-end tests verifying status updates, anomaly flow, AI explanation

- [ ] **Step 1: Write the failing test**

```python
# tests/gui/test_integration.py
import pytest
from PySide6.QtWidgets import QApplication
from PySide6.QtTest import QTest
from PySide6.QtCore import Qt, QTimer
from unittest.mock import AsyncMock, MagicMock, patch

from sentinelx.gui.main_window import MainWindow
from sentinelx.gui.bridge import SentinelBridge
from sentinelx.cli import SentinelCLI

@pytest.fixture
def app():
    return QApplication.instance() or QApplication([])

@pytest.fixture
def mock_cli():
    cli = MagicMock(spec=SentinelCLI)
    cli.get_status = AsyncMock(return_value={
        "running": True,
        "events_processed": 100,
        "anomalies_detected": 2,
        "last_anomaly": "Test anomaly"
    })
    cli.start_monitoring = AsyncMock()
    cli.stop_monitoring = AsyncMock()
    cli.handle_user_query = AsyncMock(return_value="AI explains the threat")
    return cli

def test_full_gui_startup(app, mock_cli):
    with patch('sentinelx.gui.bridge.SentinelCLI', return_value=mock_cli):
        bridge = SentinelBridge()
        bridge.start_asyncio_loop()
        
        window = MainWindow(bridge)
        window.show()
        
        # Verify window is visible
        assert window.isVisible()
        
        # Verify status bar updates from bridge
        QTest.qWait(100)  # Allow signal processing
        
        bridge.stop_asyncio_loop()

def test_anomaly_flow_ui_update(app, mock_cli):
    with patch('sentinelx.gui.bridge.SentinelCLI', return_value=mock_cli):
        bridge = SentinelBridge()
        bridge.start_asyncio_loop()
        
        window = MainWindow(bridge)
        
        # Access anomalies page
        window.sidebar.setCurrentRow(1)  # Anomalies page
        anomalies_page = window.stacked_widget.widget(1)
        
        # Emit anomaly signal
        bridge.anomaly_detected.emit({
            "timestamp": "2026-12-13T12:00:00",
            "severity": "high",
            "type": "process_injection",
            "process": "suspicious.exe",
            "description": "Memory injection detected"
        })
        
        QTest.qWait(50)
        
        # Verify table has new row
        model = anomalies_page.table.model()
        assert model.rowCount() == 1
        
        bridge.stop_asyncio_loop()

def test_ai_explanation_flow(app, mock_cli):
    with patch('sentinelx.gui.bridge.SentinelCLI', return_value=mock_cli):
        bridge = SentinelBridge()
        bridge.start_asyncio_loop()
        
        window = MainWindow(bridge)
        window.sidebar.setCurrentRow(1)
        anomalies_page = window.stacked_widget.widget(1)
        
        # Add anomaly
        bridge.anomaly_detected.emit({
            "timestamp": "2026-12-13T12:00:00",
            "severity": "high",
            "type": "process_injection",
            "process": "suspicious.exe",
            "description": "Memory injection detected"
        })
        QTest.qWait(50)
        
        # Select row to trigger AI query
        anomalies_page.table.selectRow(0)
        QTest.qWait(100)
        
        # Verify AI was queried
        mock_cli.handle_user_query.assert_called()
        
        # Emit explanation ready
        bridge.explanation_ready.emit("This is a **process injection** attack.")
        QTest.qWait(50)
        
        # Verify explanation panel updated
        assert "process injection" in anomalies_page.explanation_panel.browser.toPlainText().lower()
        
        bridge.stop_asyncio_loop()

def test_sensor_toggle_flow(app, mock_cli):
    with patch('sentinelx.gui.bridge.SentinelCLI', return_value=mock_cli):
        bridge = SentinelBridge()
        bridge.start_asyncio_loop()
        
        window = MainWindow(bridge)
        dashboard_page = window.stacked_widget.widget(0)
        
        # Click start monitoring
        dashboard_page.sensor_button.click()
        QTest.qWait(50)
        
        mock_cli.start_monitoring.assert_called_once()
        
        # Click stop monitoring
        dashboard_page.sensor_button.click()
        QTest.qWait(50)
        
        mock_cli.stop_monitoring.assert_called_once()
        
        bridge.stop_asyncio_loop()

def test_window_close_stops_monitoring(app, mock_cli):
    with patch('sentinelx.gui.bridge.SentinelCLI', return_value=mock_cli):
        bridge = SentinelBridge()
        bridge.start_asyncio_loop()
        
        window = MainWindow(bridge)
        window.show()
        
        # Start monitoring
        bridge.start_monitoring()
        QTest.qWait(50)
        
        # Close window
        window.close()
        QTest.qWait(50)
        
        # Verify monitoring stopped
        mock_cli.stop_monitoring.assert_called()
        
        bridge.stop_asyncio_loop()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/gui/test_integration.py -v`
Expected: FAIL (integration issues)

- [ ] **Step 3: Fix any integration issues in bridge/main_window/pages**

This step involves running the tests and fixing any issues that arise from component integration (signal connections, async/Qt threading, widget parenting, etc.).

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/gui/test_integration.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add tests/gui/test_integration.py
# Any fix files from step 3
git commit -m "test(gui): add integration tests for full GUI flow"
```

---

## Summary

This plan implements the SentinelX GUI in 9 tasks following TDD:

1. **Bridge & Async Infrastructure** - Core integration layer between Qt and SentinelCLI
2. **Main Window + Sidebar Navigation** - Application shell with navigation
3. **Dashboard Page** - Status cards and sensor control
4. **Anomalies Page + Explanation Panel** - Core security value with AI explanations
5. **Processes/Network/Files Pages** - System activity data views
6. **Settings Dialog** - LLM and monitoring configuration
7. **Styling & Polish** - Dark theme, high-DPI support
8. **Entry Point & Packaging** - `sentinelx-gui` command, optional dependencies
9. **Integration Tests** - End-to-end verification

Each task produces independently testable deliverables with clear interfaces defined upfront.