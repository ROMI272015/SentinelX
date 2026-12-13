# SentinelX GUI Design Document

> **Approach:** Professional Desktop (PyQt/PySide6)
> **Date:** 2026-12-13
> **Status:** Approved for Implementation

## Supersedes / Links

- Supersedes: CLI-only interface in `src/sentinelx/cli.py`
- Linked from: Implementation plan (to be created)
- User instruction: "can it have all in in GUI easy to accces"

## Intent & Why

SentinelX currently exposes all functionality through a CLI. Users need a visual, accessible interface to:
- Monitor system security status at a glance
- View real-time anomaly alerts with severity
- Browse process/network/file activity
- Get AI-powered threat explanations without typing commands
- Control the sensor (start/stop monitoring)

The GUI should feel like a professional security dashboard — clean, informative, and responsive.

## Goals

- **Real-time dashboard** showing system status, events processed, anomalies detected
- **Live anomaly feed** with severity levels and timestamps
- **Threat explanation panel** using the existing AI assistant
- **System activity views**: processes, network connections, file activity
- **Sensor control**: start/stop telemetry collection
- **Settings**: LLM provider, API keys, monitoring options
- **Cross-platform** (Windows primary, Linux/macOS compatible)

## Non-Goals

- Remote management / multi-host dashboard
- Historical forensic analysis (beyond session)
- Custom rule authoring UI
- Agent deployment/management

## Constraints

- Python 3.11+
- PySide6 (LGPL) or PyQt6 (GPL/commercial) — use PySide6 for licensing flexibility
- Must integrate with existing `SentinelCLI` class methods (`get_status`, `handle_user_query`, `record_event`, `record_anomaly`)
- Asyncio event loop must coexist with Qt event loop
- No blocking the UI during AI explanations

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                      Qt Main Window                          │
│  ┌─────────────┐ ┌───────────────────────────────────────┐  │
│  │  Sidebar    │ │           Main Content Area            │  │
│  │  (Navigation)│ │  ┌─────────────┐ ┌─────────────────┐  │  │
│  │             │ │  │  Status     │ │  Anomaly Feed   │  │  │
│  │  • Dashboard │ │  │  Cards      │ │  (Live List)    │  │  │
│  │  • Anomalies │ │  └─────────────┘ └─────────────────┘  │  │
│  │  • Processes │ │  ┌─────────────────────────────────┐  │  │
│  │  • Network   │ │  │    Threat Explanation Panel     │  │  │
│  │  • Files     │ │  │    (AI Assistant Output)        │  │  │
│  │  • Settings  │ │  └─────────────────────────────────┘  │  │
│  └─────────────┘ └───────────────────────────────────────┘  │
│  ┌─────────────────────────────────────────────────────────┐ │
│  │  Status Bar: Sensor ● Running  |  Events: 1,234  |      │ │
│  │  Anomalies: 3  |  LLM: Ollama (local)                   │ │
│  └─────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────┘
```

### Integration Layer

Create `src/sentinelx/gui/bridge.py` — a thin async bridge between Qt and the existing SentinelCLI:

```python
class SentinelBridge(QObject):
    """Qt-friendly async bridge to SentinelCLI."""
    status_updated = Signal(dict)
    anomaly_detected = Signal(dict)
    explanation_ready = Signal(str)
    error_occurred = Signal(str)
    
    def __init__(self):
        self.cli = SentinelCLI()
        self._asyncio_loop = None
    
    async def start_monitoring(self): ...
    async def stop_monitoring(self): ...
    async def query_ai(self, prompt: str): ...
    def get_status(self) -> dict: ...
```

Use `asyncio.run_coroutine_threadsafe` to run async CLI methods from Qt slots, and `QTimer` for periodic status polling.

## Data Flow

1. **Startup**: Bridge creates `SentinelCLI`, starts asyncio loop in background thread
2. **Periodic Poll** (every 2s): `QTimer` → `bridge.get_status()` → update status cards
3. **Anomaly Detection**: Background sensor → `cli.record_anomaly()` → emits `anomaly_detected` signal → UI adds to feed
4. **AI Query**: User clicks "Explain" → `bridge.query_ai()` → async `explain_threat()` → `explanation_ready` signal → UI updates panel
5. **Sensor Control**: Toggle button → `bridge.start_monitoring()` / `stop_monitoring()`

## UI Components

### 1. Main Window (`MainWindow`)
- `QMainWindow` with sidebar (`QListWidget` or `QTreeWidget`) + stacked widget for pages
- Menu bar: File (Exit), View (Toggle Sidebar), Help (About)
- Status bar with live indicators

### 2. Dashboard Page
- **Status Cards** (QWidget grid): Running, Events Processed, Anomalies Detected, Last Anomaly
- **Sensor Toggle**: Large button Start/Stop Monitoring
- **Quick Stats**: Mini charts (optional, using `pyqtgraph` or simple labels)

### 3. Anomalies Page
- **Table View** (`QTableView` + `QStandardItemModel`):
  - Columns: Time, Severity (color-coded), Type, Process, Description
  - Row click → loads explanation in panel
- **Toolbar**: Filter by severity, clear list, export CSV

### 4. Processes / Network / Files Pages
- **Table Views** with relevant columns
- **Refresh button** (triggers sensor query)
- **Search/filter** box

### 5. Threat Explanation Panel (Persistent, bottom or right)
- **Markdown viewer** (`QTextBrowser` with markdown support)
- **Copy button**, **Refresh/Re-explain button**
- Shows "No anomaly selected" when empty

### 6. Settings Dialog (`QDialog`)
- **LLM Provider**: ComboBox (Ollama, OpenAI, Anthropic, None)
- **API Key** fields (password mode)
- **Model selection** per provider
- **Monitoring options**: ETW/Sysmon paths, poll intervals
- **Save/Reset/Cancel**

## Async/Qt Integration Strategy

```
┌──────────────────┐     ┌──────────────────┐
│   Qt Main Thread │     │  Asyncio Thread  │
│  (Event Loop)    │     │  (Background)    │
│                  │     │                  │
│  QTimer ─────────┼────►│ bridge.get_status│
│  Signals ◄───────┼─────│ cli.record_*     │
│  Slots ──────────┼────►│ explain_threat() │
└──────────────────┘     └──────────────────┘
```

- Run asyncio loop in a dedicated `QThread` using `asyncio.new_event_loop()`
- Use `asyncio.run_coroutine_threadsafe()` from Qt slots to call async methods
- Emit Qt signals from asyncio callbacks using `QMetaObject.invokeMethod` or thread-safe signal emission
- **Alternative**: Use `qasync` library for cleaner integration (adds dependency)

## Dependencies

Add to `pyproject.toml`:
```toml
[project.optional-dependencies]
gui = [
    "pyside6>=6.6",      # or "pyqt6>=6.6"
    "qasync>=0.23",      # optional: cleaner async/Qt integration
    "pyqtgraph>=0.13",   # optional: charts on dashboard
]
```

## File Structure

```
src/sentinelx/
├── gui/
│   ├── __init__.py
│   ├── bridge.py          # Async bridge to SentinelCLI
│   ├── main_window.py     # MainWindow class
│   ├── pages/
│   │   ├── __init__.py
│   │   ├── dashboard.py   # DashboardPage
│   │   ├── anomalies.py   # AnomaliesPage
│   │   ├── processes.py   # ProcessesPage
│   │   ├── network.py     # NetworkPage
│   │   ├── files.py       # FilesPage
│   │   └── settings.py    # SettingsDialog
│   ├── widgets/
│   │   ├── __init__.py
│   │   ├── status_card.py # Reusable status card
│   │   ├── anomaly_table.py
│   │   └── explanation_panel.py
│   └── resources/
│       ├── icons/         # SVG icons
│       └── styles.qss     # Optional QSS styling
├── cli.py                 # Existing (unchanged)
└── __main__.py            # New: python -m sentinelx.gui
```

## Entry Point

Add to `pyproject.toml`:
```toml
[project.scripts]
sentinelx = "sentinelx.cli:main"
sentinelx-gui = "sentinelx.gui.__main__:main"
```

## Styling

- **Theme**: Dark mode default (security tool aesthetic), light mode optional
- **Colors**: 
  - Background: `#1e1e2e` (dark), `#f5f5f5` (light)
  - Surface: `#282a36` / `#ffffff`
  - Primary: `#bd93f9` (purple)
  - Danger: `#ff5555` (anomalies)
  - Warning: `#ffb86c`
  - Success: `#50fa7b`
  - Text: `#f8f8f2` / `#282a36`
- **Fonts**: System monospace for tables, system sans-serif for UI
- **Icons**: Use Qt built-in + custom SVGs for anomaly severities

## Testing Strategy

- Unit test `SentinelBridge` with mocked `SentinelCLI`
- Widget tests using `pytest-qt` for page components
- Integration test: launch GUI, verify status updates, simulate anomaly
- Headless CI: `xvfb-run pytest` for Qt tests

## Implementation Order

1. **Bridge & Async Infrastructure** — core integration layer
2. **Main Window + Sidebar Navigation** — shell
3. **Dashboard Page** — status cards, sensor toggle
4. **Anomalies Page + Explanation Panel** — core value
5. **Processes/Network/Files Pages** — data views
6. **Settings Dialog** — configuration
7. **Styling & Polish** — themes, icons, responsiveness
8. **Entry Point & Packaging** — `sentinelx-gui` command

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

**Approval:** This design is approved. Proceed to implementation plan.