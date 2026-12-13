# SentinelX: AI-Powered Endpoint Protection & REA Security Assistant Design Document

## 1. Intent & The "Why"
Traditional antivirus solutions rely heavily on static file signatures and black-box rule matching. When threats are detected (or missed), users receive cryptically named alerts (e.g., `HEUR:Trojan.Win32.Generic`) without context on *what* happened, *why* it is dangerous, or *how* to respond.

**SentinelX** changes endpoint security by framing system behaviors into a clear **Resource-Event-Agent (REA)** model. By treating system operations (process spawns, file writes, registry updates, socket connections) as economic/action exchanges between Agents and Resources, SentinelX provides:
1. **Behavioral Anomaly Detection** using graph patterns rather than static signatures.
2. **Transparent Threat Investigation** via an AI Security Assistant that reconstructs event chains into understandable human narratives.

---

## 2. Goals, Non-Goals, & Anti-Goals

### Goals
- **User-Space Telemetry Collector**: Ingest Windows ETW (Event Tracing for Windows) / Sysmon events for Process, File, Registry, and Network activity cleanly in user-space.
- **In-Memory REA Security Engine**: Map raw Windows event streams into an operational REA Graph structure (`Agents`, `Events`, `Resources`).
- **Graph Anomaly Detection**: Evaluate incoming event graphs against behavioral heuristic rules and graph pattern invariants (e.g., untrusted parent process spawning shell executable, rapid file modification across directories).
- **AI Security Assistant**: Reconstruct attack graph context into plain-English explainable summaries using an LLM integration (local/cloud-agnostic interface).
- **CLI / REST Interface**: Provide a real-time monitor and interactive query CLI for security status and threat investigation.

### Non-Goals
- **Kernel-Level Minifilter Driver**: No custom kernel-mode drivers (`.sys` files) for initial V1 architecture to ensure cross-machine stability, zero BSOD risk, and rapid setup.
- **Enterprise Fleet Management**: V1 focuses on single-host endpoint protection, not multi-tenant cloud SIEM management.

### Anti-Goals
- **Opaque Alerting**: Never output cryptic malware codes without human-understandable context.
- **High Resource Footprint**: Never consume excessive CPU/RAM idling; the REA event buffer must use bounded windowing.

---

## 3. Architecture & System Overview

```
 [ Windows ETW / Sysmon Stream ]
              │
              ▼
    [ Telemetry Sensor Layer ] (Process, File, Registry, Net Event Ingestion)
              │
              ▼
   [ REA Engine & Graph Mapper ] 
     ├── Agents: (Users, Processes, PIDs, Remote IPs)
     ├── Events: (Spawn, Write, Read, Connect, Inject)
     └── Resources: (Files, RegKeys, Sockets, Executables)
              │
              ▼
   [ Behavioral Anomaly Engine ] ──► (Invariants & Pattern Matching)
              │
              ▼ (Triggered Threat Chain)
   [ AI Security Assistant ] (Narrative Synthesis & Threat Explanation)
              │
              ▼
 [ Interactive CLI / User UI ]
```

---

## 4. Technical Stack & Data Specifications

- **Language / Runtime**: Python 3.11+ (Typed, `asyncio`)
- **REA Graph Model**: `networkx` or in-memory directional graph store with temporal windowing.
- **Event Source**: Windows Event Log / ETW listener (`pywin32` / `evtx` / Sysmon XML stream parser).
- **AI Integration**: Abstract LLM Provider Interface (`OpenAI`, `Ollama`/Local LLM, `Anthropic`).
- **Testing**: `pytest`, `pytest-asyncio` with synthetic Windows event fixtures.

---

## 5. Approaches Considered & Selected

1. **Approach 1: User-Space Telemetry + In-Memory REA Engine (SELECTED)**
   - *Trade-offs*: Fast, safe, no kernel risk, highly testable across platforms using event fixtures.
   - *Decision*: Adopted for V1 architecture.

2. **Approach 2: Kernel Driver Minifilter**
   - *Trade-offs*: Highly tamper-resistant but high setup complexity and BSOD risk.
   - *Decision*: Rejected for V1; deferred to future enterprise extensions.

3. **Approach 3: Pure Post-Mortem Log Forensic Tool**
   - *Trade-offs*: Low footprint, but lacks real-time protection capabilities.
   - *Decision*: Rejected; SentinelX requires real-time behavior monitoring.
