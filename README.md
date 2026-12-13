# SentinelX: AI-Powered Endpoint Protection

SentinelX is a Python desktop application for endpoint security monitoring, anomaly detection, and AI-assisted threat analysis. It combines a PySide6 graphical interface with asynchronous background monitoring and modular security components.

## Overview

SentinelX provides a centralized interface for monitoring endpoint activity and investigating potentially suspicious behavior.

The application combines system event monitoring, security analysis, and AI-powered explanations to help users understand detected anomalies and potential threats.

## Key Features

- **Live Monitoring:** Monitor system events and process activity in the background.
- **Anomaly Detection:** Identify unusual behavior through the anomaly detection engine.
- **REA Security Engine:** Analyze security-related events using the project's REA engine.
- **AI Security Assistant:** Generate AI-powered explanations of potential threats using an integrated LLM.
- **Interactive Desktop GUI:** Navigate between Dashboard, Anomalies, Processes, Network, Files, and Settings pages.
- **CLI Support:** Interact with SentinelX through the command-line interface.
- **Asynchronous Processing:** Run background monitoring using asyncio and QThread integration.

## Architecture

SentinelX follows a modular architecture that separates the graphical interface, background execution, and security analysis components.

```mermaid
flowchart TB
    User([User])

    subgraph GUI["Presentation Layer"]
        MainWindow["Main Window"]
        Pages["GUI Pages"]
        MainWindow --> Pages
    end

    subgraph Bridge["Integration Layer"]
        SentinelBridge["SentinelBridge"]
        Signals["PySide6 Signals"]
    end

    subgraph Background["Background Execution"]
        QThread["Worker QThread"]
        Asyncio["Asyncio Event Loop"]
        QThread --> Asyncio
    end

    subgraph Core["Core Security Components"]
        Sensor["Sensor"]
        REA["REA Engine"]
        Anomaly["Anomaly Engine"]
        AI["AI Assistant"]
        CLI["SentinelCLI"]
    end

    User --> MainWindow
    Pages <--> SentinelBridge
    SentinelBridge <--> Signals
    SentinelBridge --> QThread
    Asyncio <--> CLI
    CLI --> Sensor
    Sensor --> REA
    REA --> Anomaly
    Anomaly --> AI
    Signals --> Pages
```

### Core Components

| Component | Responsibility |
|---|---|
| `SentinelBridge` | Connects the GUI with background asynchronous operations and manages communication between threads. |
| `MainWindow` | Provides the main application window, navigation, and page management. |
| `SentinelCLI` | Provides command-line interaction and monitoring controls. |
| `sensor.py` | Handles system monitoring and event collection. |
| `rea_engine.py` | Implements the REA security analysis functionality. |
| `anomaly_engine.py` | Handles behavioral anomaly detection. |
| `ai_assistant.py` | Integrates LLM functionality for AI-assisted threat explanations. |
| GUI Pages | Provide Dashboard, Anomalies, Processes, Network, Files, and Settings interfaces. |

### Threading and Asynchronous Processing

SentinelX uses a combination of PySide6 and asyncio to keep background monitoring separate from the graphical interface.

- **GUI Thread:** Runs the Qt event loop and manages widgets and user interaction.
- **Worker Thread:** Uses QThread to host the background asyncio event loop.
- **Communication:** PySide6 signals communicate status updates and detected anomalies between background processing and the GUI.
- **Shutdown Management:** The bridge manages asynchronous loop shutdown and worker-thread cleanup.

This approach allows background monitoring to operate without blocking normal GUI interaction.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python 3.11+ | Main programming language |
| PySide6 | Desktop graphical interface |
| asyncio | Asynchronous background processing |
| QThread | Background thread execution |
| Pydantic | Data validation and configuration |
| NetworkX | Graph-based analysis |
| OpenAI / Anthropic | Optional LLM integrations |
| pytest | Automated testing |

## Installation

### Prerequisites

- Python 3.11 or newer
- pip
- Git

### 1. Clone the repository

```bash
git clone git@github.com:ROMI272015/SentinelX.git
cd SentinelX
```

### 2. Create a virtual environment

```bash
python3 -m venv .venv
```

Activate it:

**Linux / WSL / macOS**

```bash
source .venv/bin/activate
```

**Windows PowerShell**

```powershell
.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

Install the project with its GUI dependencies:

```bash
pip install -e ".[gui]"
```

If you also want the optional AI integrations, install the relevant optional dependencies configured by the project.

## Usage

### Launch the GUI

```bash
sentinelx-gui
```

### Launch the CLI

```bash
sentinelx
```

## Testing

Run the test suite from the project root:

```bash
python -m pytest tests/ -v
```

## Project Structure

```text
SentinelX/
├── src/
│   └── sentinelx/
│       ├── gui/
│       │   ├── pages/
│       │   ├── widgets/
│       │   ├── bridge.py
│       │   └── main_window.py
│       ├── ai_assistant.py
│       ├── anomaly_engine.py
│       ├── cli.py
│       ├── config.py
│       ├── rea_engine.py
│       └── sensor.py
├── tests/
├── docs/
│   └── superpowers/
│       ├── plans/
│       └── specs/
├── pyproject.toml
├── sentinelx-gui
├── .gitignore
└── README.md
```

## Development Notes

One important engineering area in SentinelX is the lifecycle management of the background asyncio event loop and its associated QThread.

The GUI bridge includes shutdown handling designed to prevent duplicate cleanup operations and ensure the background thread is stopped when the application closes.

## Future Improvements

Potential areas for future development include:

- More advanced behavioral detection rules.
- Expanded endpoint event monitoring.
- Improved threat investigation and reporting.
- Additional AI-assisted security analysis.
- More comprehensive GUI and integration testing.
- Application packaging and distribution.

## License

See the [LICENSE](LICENSE) file for licensing information.
