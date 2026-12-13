# SentinelX: AI-Powered Endpoint Protection

SentinelX is a Python desktop application for endpoint security monitoring, behavioral anomaly detection, and AI-assisted threat analysis.

Built with PySide6, asyncio, and NetworkX, the project explores how endpoint telemetry can be represented as security relationships, analyzed for suspicious behavior, and explained through an AI-assisted interface.

> **Project status:** Active development. Telemetry simulation, Sysmon XML parsing, REA graph construction, anomaly detection, and GUI components are implemented. Full live telemetry collection and end-to-end integration are still under development.

## Key Features

- **Desktop GUI:** Dashboard, Anomalies, Processes, Network, Files, and Settings pages.
- **Telemetry Sensor:** Asynchronous generation of simulated Windows-style security events.
- **Sysmon XML Parsing:** Converts supported Sysmon XML events into standardized event data.
- **REA Security Engine:** Represents process activity and resource interactions using a directed NetworkX graph.
- **Behavioral Anomaly Detection:** Evaluates REA graphs against registered security invariants.
- **AI Security Assistant:** Generates human-readable explanations of detected anomalies, with configurable provider support.
- **CLI:** Provides command-line interaction and status queries.
- **Asynchronous Architecture:** Uses asyncio and QThread to keep background operations separate from GUI interaction.

## Architecture

SentinelX is organized into separate presentation, integration, and security-analysis components.

```mermaid
flowchart TB
    User([User])

    subgraph UI["Presentation Layer"]
        MainWindow["MainWindow"]
        Pages["GUI Pages"]
        MainWindow --> Pages
    end

    subgraph Integration["Integration Layer"]
        Bridge["SentinelBridge"]
        Signals["PySide6 Signals"]
        Bridge <--> Signals
    end

    subgraph Background["Background Execution"]
        Thread["QThread"]
        Loop["Asyncio Event Loop"]
        Thread --> Loop
    end

    subgraph CLI["CLI and AI"]
        Command["SentinelCLI"]
        Assistant["AI Assistant"]
        Command --> Assistant
    end

    subgraph Security["Security Analysis Modules"]
        Sensor["Telemetry Sensor"]
        Queue["Asyncio Queue"]
        Parser["Sysmon XML Parser"]
        REA["REA Graph Builder"]
        Anomaly["Anomaly Engine"]
        Sensor --> Queue
        Parser --> REA
        REA --> Anomaly
    end

    User --> MainWindow
    Pages <--> Bridge
    Bridge --> Thread
    Loop <--> Command
    Anomaly --> Assistant
```

**Architecture note:** The diagram shows the project's components and their intended relationships. The sensor, REA engine, and anomaly engine are implemented as separate modules; their complete automatic integration into the GUI monitoring workflow remains future work.

### Core Components

| Component | Responsibility |
|---|---|
| `SentinelBridge` | Connects the GUI with asynchronous operations and manages communication signals. |
| `MainWindow` | Main Qt window, navigation, and page management. |
| `SentinelCLI` | Command-line interaction and status management. |
| `sensor.py` | Generates simulated telemetry events and parses Sysmon XML. |
| `rea_engine.py` | Builds and manages Resource-Event-Agent graphs. |
| `anomaly_engine.py` | Evaluates graph data against behavioral security invariants. |
| `ai_assistant.py` | Generates human-readable threat explanations. |

### Threading Model

- **GUI Thread:** Runs the Qt event loop and manages widgets.
- **Worker Thread:** Uses QThread to host the asynchronous event loop.
- **Communication:** PySide6 signals transfer status and event updates between components.
- **Shutdown Management:** The bridge includes explicit shutdown handling for its background thread and event loop.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python 3.11+ | Main programming language |
| PySide6 | Desktop GUI |
| asyncio | Asynchronous operations |
| QThread | Background execution |
| NetworkX | REA graph representation |
| Pydantic | Data validation |
| EVTX | Windows event log parsing dependency |
| pywin32 | Windows-specific integration dependency |
| OpenAI / Anthropic | Optional AI integrations |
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

For the desktop GUI:

```bash
python -m pip install -e ".[gui]"
```

For GUI, AI integrations, and development/testing dependencies:

```bash
python -m pip install -e ".[gui,llm,dev]"
```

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

Run the test suite:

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
├── LICENSE
└── README.md
```

## Development Roadmap

- Integrate live Windows ETW/Sysmon telemetry collection.
- Connect the sensor, REA engine, and anomaly engine into a complete monitoring pipeline.
- Connect the analysis pipeline to the GUI.
- Expand behavioral detection rules.
- Improve threat investigation and reporting.
- Expand automated integration testing.
- Package the application for easier distribution.

## License

This project is licensed under the MIT License. See [LICENSE](LICENSE) for details.
