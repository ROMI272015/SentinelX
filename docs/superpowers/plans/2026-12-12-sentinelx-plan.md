# SentinelX Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a user-space endpoint protection platform that monitors Windows system behavior, detects anomalous REA graph patterns, and provides AI-powered threat explanations via an LLM assistant.

**Architecture:** The system implements a Telemetry Sensor Layer that ingests Windows ETW/Sysmon events (Process, File, Registry, Network) into an asyncio pipeline. Raw events flow into an In-Memory REA Security Engine that maps events into a Resource-Event-Agent graph structure with temporal windowing. A Behavioral Anomaly Engine evaluates incoming event graphs against invariants (e.g., untrusted parent process spawning shell executable, rapid file modification across directories). When invariants are violated, the AI Security Assistant reconstructs the attack chain into plain-English narratives using an abstract LLM Provider Interface. A real-time CLI provides monitoring and interactive query capabilities.

**Tech Stack:** Python 3.11+, asyncio, networkx for REA graph store, pywin32/evtx for ETW/Sysmon event ingestion, Pydantic for data modeling, abstract LLM Provider Interface (OpenAI/Ollama/Anthropic), pytest/pytest-asyncio for testing.

**Spec:** /home/erohwan/CLAUDE_PROJECT/docs/superpowers/specs/2026-12-12-sentinelx-design.md

## Global Constraints

- Language / Runtime: Python 3.11+ (Typed, asyncio)
- REA Graph Model: networkx or in-memory directional graph store with temporal windowing
- Event Source: Windows Event Log / ETW listener (pywin32 / evtx / Sysmon XML stream parser)
- AI Integration: Abstract LLM Provider Interface (OpenAI, Ollama/Local LLM, Anthropic)
- Testing: pytest, pytest-asyncio with synthetic Windows event fixtures
- No kernel-level minifilter drivers (V1 architecture, user-space only)
- No enterprise fleet management (V1 focuses on single-host endpoint protection)
- Never output cryptic malware codes without human-understandable context
- REA event buffer must use bounded windowing; never consume excessive CPU/RAM idling

## Review Focus

- ETW event ingestion failure or data loss: events must not silently drop; ingestion pipeline must report backpressure and connection errors
- REA graph memory growth: unbounded temporal windows must be bounded to prevent OOM under sustained event rates
- LLM provider abstraction boundary: code must remain cloud-agnostic and fall back gracefully when no LLM is available
- Anomaly detection invariant correctness: pattern matching rules must not produce false positives on legitimate Windows behavior
- CLI output format: all user-facing threat explanations must be in plain English, never cryptic codes

---
## Task Breakdown

### Task 1: Project Scaffold & Configuration

**Files:**
- Create: `src/sentinelx/__init__.py`
- Create: `src/sentinelx/config.py`
- Create: `pyproject.toml`
- Create: `tests/__init__.py`
- Create: `tests/test_config.py`

**Interfaces:**
- Consumes: None (foundational task)
- Produces: Project structure with config module exporting LLM_PROVIDER, WINDOW_EVENT_SOURCES, REA_GRAPH_WINDOW_SECONDS

- [ ] **Step 1: Write the failing test**

```python
def test_project_scaffold_exists():
    import os
    assert os.path.exists("pyproject.toml")
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_config.py::test_project_scaffold_exists -v`
Expected: FAIL with "No such file or directory"

- [ ] **Step 3: Implement project scaffold**

Create `pyproject.toml` with Python 3.11+ dependency declarations, `src/sentinelx/__init__.py` package scaffold, `src/sentinelx/config.py` with configuration defaults (LLM provider abstraction, event source paths, REA graph window size).

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_config.py::test_project_scaffold_exists -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add pyproject.toml src/sentinelx/__init__.py src/sentinelx/config.py tests/test_config.py
git commit -m "feat: add project scaffold and configuration"
```
### Task 2: REA Security Engine

**Files:**
- Create: `src/sentinelx/rea_engine.py`
- Create: `tests/test_rea_engine.py`

**Interfaces:**
- Consumes: None (foundational engine)
- Produces: REA graph data structure with `Agent`, `Event`, `Resource` nodes and temporal windowing; exports `build_rea_graph(events)`, `add_temporal_window(graph, seconds)`

- [ ] **Step 1: Write the failing test**

```python
def test_rea_graph_creation():
    from sentinelx.rea_engine import build_rea_graph
    events = []
    result = build_rea_graph(events)
    assert result is not None
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_rea_engine.py::test_rea_graph_creation -v`
Expected: FAIL with "Cannot import name 'build_rea_graph' from 'sentinelx.rea_engine'"

- [ ] **Step 3: Implement REA Security Engine**

Create `src/sentinelx/rea_engine.py` with `build_rea_graph(events)` function that maps raw event data into a networkx directional graph with `Agent`, `Event`, `Resource` node types and temporal windowing. Add `add_temporal_window(graph, seconds)` to enforce bounded windows.

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_rea_engine.py::test_rea_graph_creation -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add src/sentinelx/rea_engine.py tests/test_rea_engine.py
git commit -m "feat: add REA Security Engine with graph mapping and temporal windowing"
```
### Task 3: Telemetry Sensor Layer

**Files:**
- Create: `src/sentinelx/sensor.py`
- Create: `tests/test_sensor.py`

**Interfaces:**
- Consumes: None (foundational layer)
- Produces: Async event stream of typed Windows events (ProcessCreate, FileWrite, RegistryModify, NetworkConnect) emitted via asyncio Queue; exports `start_telemetry_sensor(queue)`, `stop_telemetry_sensor()`

- [ ] **Step 1: Write the failing test**

```python
def test_sensor_can_start():
    from sentinelx.sensor import start_telemetry_sensor, stop_telemetry_sensor
    import asyncio
    queue = asyncio.Queue()
    task = asyncio.create_task(start_telemetry_sensor(queue))
    await asyncio.sleep(0.1)
    task.cancel()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_sensor.py::test_sensor_can_start -v`
Expected: FAIL with "Cannot import name 'start_telemetry_sensor' from 'sentinelx.sensor'"

- [ ] **Step 3: Implement Telemetry Sensor Layer**

Create `src/sentinelx/sensor.py` with async telemetry ingestion using `pywin32` ETW or `evtx` parser. Implement `start_telemetry_sensor(queue)` and `stop_telemetry_sensor()` that yield typed event dicts (timestamp, event_type, source_name, details) into the asyncio Queue. Support Sysmon XML stream parsing as fallback.

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_sensor.py::test_sensor_can_start -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add src/sentinelx/sensor.py tests/test_sensor.py
git commit -m "feat: add Telemetry Sensor Layer with ETW/Sysmon event ingestion"
```
### Task 4: Behavioral Anomaly Engine

**Files:**
- Create: `src/sentinelx/anomaly_engine.py`
- Create: `tests/test_anomaly_engine.py`

**Interfaces:**
- Consumes: REA graph from `sentinelx.rea_engine` (typed event streams)
- Produces: `AnomalyEvent` objects with `severity` (low/medium/high/critical), `invariant_violation` description, `attack_chain_summary`; exports `check_anomalies(rea_graph)`, `register_invariant(name, pattern)`

- [ ] **Step 1: Write the failing test**

```python
def test_anomaly_detection_basic():
    from sentinelx.anomaly_engine import check_anomalies, register_invariant
    graph = {"nodes": [], "edges": []}
    register_invariant("test_invariant", lambda g: [])
    result = check_anomalies(graph)
    assert isinstance(result, list)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_anomaly_engine.py::test_anomaly_detection_basic -v`
Expected: FAIL with "Cannot import name 'check_anomalies' from 'sentinelx.anomaly_engine'"

- [ ] **Step 3: Implement Behavioral Anomaly Engine**

Create `src/sentinelx/anomaly_engine.py` with `check_anomalies(rea_graph)` that evaluates incoming REA graphs against behavioral heuristic invariants (e.g., untrusted parent process spawning shell executable, rapid file modification across directories). Implement `register_invariant(name, pattern)` to allow dynamic invariant registration. Return `AnomalyEvent` objects for each violation.

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_anomaly_engine.py::test_anomaly_detection_basic -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add src/sentinelx/anomaly_engine.py tests/test_anomaly_engine.py
git commit -m "feat: add Behavioral Anomaly Engine with invariant checking"
```
### Task 5: AI Security Assistant

**Files:**
- Create: `src/sentinelx/ai_assistant.py`
- Create: `tests/test_ai_assistant.py`

**Interfaces:**
- Consumes: `AnomalyEvent` objects from `sentinelx.anomaly_engine`
- Produces: Plain-English narrative threat summaries via LLM; exports `explain_threat(anomaly_event)`, `set_llm_provider(provider)`

- [ ] **Step 1: Write the failing test**

```python
def test_ai_can_explain_threat():
    from sentinelx.ai_assistant import explain_threat, set_llm_provider
    from sentinelx.anomaly_engine import AnomalyEvent
    event = AnomalyEvent(
        invariant_violation="untrusted_parent_shell",
        severity="high",
        attack_chain_summary="test"
    )
    set_llm_provider("mock")
    result = explain_threat(event)
    assert "untrusted parent process" in result.lower()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_ai_assistant.py::test_ai_can_explain_threat -v`
Expected: FAIL with "Cannot import name 'explain_threat' from 'sentinelx.ai_assistant'"

- [ ] **Step 3: Implement AI Security Assistant**

Create `src/sentinelx/ai_assistant.py` with `explain_threat(anomaly_event)` that takes an `AnomalyEvent` and produces a plain-English narrative using the abstract LLM Provider Interface. Implement `set_llm_provider(provider)` to support OpenAI, Ollama, or Anthropic backends. Fall back to template-based explanation when no LLM is available.

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_ai_assistant.py::test_ai_can_explain_threat -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add src/sentinelx/ai_assistant.py tests/test_ai_assistant.py
git commit -m "feat: add AI Security Assistant with LLM-powered threat explanation"
```
### Task 6: Interactive CLI / User UI

**Files:**
- Create: `src/sentinelx/cli.py`
- Create: `tests/test_cli.py`

**Interfaces:**
- Consumes: REA graphs from `sentinelx.rea_engine`, `AnomalyEvent` from `sentinelx.anomaly_engine`, threat explanations from `sentinelx.ai_assistant`
- Produces: Real-time monitor display and interactive query CLI; exports `run_cli()`, `handle_user_query(query)`

- [x] **Step 1: Write the failing test**

```python
def test_cli_runs():
    from sentinelx.cli import run_cli
    import pytest
    # Test that CLI entry point is callable
    assert callable(run_cli)
```

- [x] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_cli.py::test_cli_runs -v`
Expected: FAIL with "Cannot import name 'run_cli' from 'sentinelx.cli'"

- [x] **Step 3: Implement Interactive CLI / User UI**

Create `src/sentinelx/cli.py` with `run_cli()` that provides a real-time monitor display of telemetry events and anomaly detections. Implement `handle_user_query(query)` for interactive threat investigation. Support keyboard interrupt (Ctrl+C) graceful shutdown. Display threat summaries from AI Security Assistant in plain English.

- [x] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_cli.py::test_cli_runs -v`
Expected: PASS

- [x] **Step 5: Commit**

```bash
git add src/sentinelx/cli.py tests/test_cli.py
git commit -m "feat: add Interactive CLI / User UI for real-time monitoring and threat investigation"
```
## Execution Handoff

**Plan complete and saved to `docs/superpowers/plans/2026-12-12-sentinelx-plan.md`. Please review the plan. Which execution approach would you prefer?**

- **Subagent-driven** - A fresh subagent implements each task and a fresh reviewer checks it before the next one starts, then a whole-branch review at the end. Most thorough; costs a fresh context per task and per review.
- **Native** - I implement every task myself in this session, the way this harness runs work, then one fresh reviewer on the most capable model checks the whole branch. Cheapest and fastest; no independent review until the end. Runs well with a mid-tier session model, since the plan carries the design.

**For this plan I recommend subagent-driven**, because the plan has 6 tasks with interdependent interfaces (REA engine feeds telemetry sensor, anomaly engine consumes REA graphs, AI assistant consumes anomaly events, CLI consumes all above). The task boundaries are clean but the data flow between tasks requires coordination. Subagent-driven ensures each interface is verified independently before integration.

Does the plan capture what you want, and which approach should we use?