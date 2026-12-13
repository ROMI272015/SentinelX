# SentinelX: AI-Powered Endpoint Protection

A desktop GUI application for AI-powered endpoint protection and REA (Runtime Exploit Analysis) security monitoring, built with PySide6 and Python.

---

## Overview

SentinelX provides real-time threat detection and analysis for endpoint systems. The application combines a PySide6 GUI frontend with an asyncio-based backend that monitors system events, detects anomalies, and provides AI-powered threat explanations.

### Key Features

- **Live monitoring** of system events and process activity
- **Anomaly detection** using the REA engine
- **AI-powered threat explanations** via integrated LLM
- **Multi-page GUI** with dashboard, anomalies, processes, network, and files views
- **CLI integration** for command-line interaction
- **Background monitoring** with QThread/asyncio integration

---

## Architecture

The project follows a modular architecture with clear separation between GUI, core logic, and CLI:

```
┌─────────────────────────────────────────────────────────────────┐
│                      SentinelX GUI                             │
│                                                                  │
│  +----------------------+    +----------------------+          │
│  | MainWindow (Qt)     │←→  | SentinelBridge       │←→  │
│  |  - Sidebar nav      │    |  - QThread + asyncio │          │
│  |  - Page stack        │    |  - Signals           │          │
│  |  - Status bar        │    |  - _stop_asyncio_loop│          │
│  +----------------------+    |  - __del__ cleanup   │          │
│                              +----------------------+          │
│                                 ▲ ▲ ▲                          │
│                                 │ │ │                          │
│                       Signals│ │ Signals                  │
│                                 │ │ │                          │
│  +----------------------+    ▼ ▼ ▼                          │
│  | GUI Pages (6 pages)   │    anomaly_engine.py        │
│  |  - Dashboard         │    ai_assistant.py            │
│  |  - Anomalies        │    config.py                  │
│  |  - Processes        │    cli.py                     │
│  |  - Network         │    sensor.py                  │
│  |  - Files           │    rea_engine.py                │
│  |  - Settings        └─────────────────────────────────┘
│  +----------------------+
│                                                                  │
│                          src/sentinelx/                       │
└─────────────────────────────────────────────────────────────────┘
```

### Core Components

| Component | Purpose |
|-----------|---------|
| **SentinelBridge** (`bridge.py`) | Central hub: manages QThread + asyncio event loop, signals, and cleanup |
| **MainWindow** (`gui/main_window.py`) | Qt main window with sidebar navigation and page stack |
| **SentinelCLI** (`cli.py`) | Interactive CLI: status, commands, monitoring start/stop |
| **AnomalyEngine** (`anomaly_engine.py`) | REA security engine for threat detection |
| **AIAssistant** (`ai_assistant.py`) | LLM integration for threat explanations |
| **6 GUI Pages** | Dashboard, Anomalies, Processes, Network, Files, Settings |

### Threading Model

- **GUI Thread**: Main Qt event loop; owns QTimer, widgets, and all UI elements
- **Worker Thread**: QThread runs the asyncio event loop for background monitoring
- **Cross-thread communication**: PySide6 Signals (`status_updated`, `anomaly_detected`, etc.)
- **Safe shutdown**: `_stop_asyncio_loop()` with `_stopped` flag prevents double `quit()`/`wait()` race condition

### Data Flow

1. **Monitoring starts** → `start_monitoring()` → `SentinelCLI.running = True`
2. **Asyncio loop** monitors system events in background thread
3. **Anomaly detected** → `anomaly_detected.emit(dict)` → GUI pages update
4. **User query** → `query_ai(prompt)` → `handle_user_query()` → LLM explanation
5. **Status poll** → `_poll_status()` → `call_soon_threadsafe()` → event loop → status updated
6. **Window closes** → `closeEvent()` → `stop_monitoring()` → `quit()` + `wait()`

### Shutdown Sequence

The `_stopped` flag ensures idempotent cleanup:

```
_explicit shutdown (user closes window):
  _stop_asyncio_loop()
    → sets _stopped = True
    → loop.call_soon_threadsafe(loop.stop)
    → thread.quit() + thread.wait()
    → __del__ checks not _stopped → SKIPS cleanup ✓

_Garbage collection (__del__):
  __del__ checks not _stopped → if already stopped, SKIPS ✓
    if not stopped → stop loop + quit() + wait()
```

### Requirements

- Python >= 3.11
- PySide6 >= 6.7.0
- networkx >= 3.2
- pydantic >= 2.7
- Optional: openai, anthropic for AI features

### Installation

```bash
pip install -e .
# Or with GUI dependencies:
pip install -e .[gui]
```

### Usage

**GUI mode:**
```bash
sentinelx-gui
```

**CLI mode:**
```bash
sentinelx
```

---

## Development

### Test Suite

Run all integration tests:
```bash
python3 -m pytest tests/ -v
```

All 82 tests pass with exit code 0.

### Key Files

- `src/sentinelx/gui/bridge.py` - Core bridge with QThread/asyncio management
- `src/sentinelx/gui/main_window.py` - GUI main window
- `src/sentinelx/gui/pages/` - Page components (6 pages)
- `src/sentinelx/gui/widgets/` - Reusable widgets
- `src/sentinelx/cli.py` - Command-line interface
- `src/sentinelx/anomaly_engine.py` - Threat detection engine
- `src/sentinelx/ai_assistant.py` - AI explanation service

### Recent Fix

Fixed QThread shutdown SIGABRT (exit code 134) by adding `_stopped` flag to `SentinelBridge` that prevents double `quit()`/`wait()` calls when both explicit `_stop_asyncio_loop()` and `__del__` run during garbage collection.