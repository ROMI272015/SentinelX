"""SentinelX configuration module."""

from enum import Enum
from typing import Literal


class LLMProvider(str, Enum):
    """Supported LLM provider types."""

    OPENAI = "openai"
    OLLAMA = "ollama"
    ANTHROPIC = "anthropic"
    MOCK = "mock"


class EventSource(str, Enum):
    """Windows event source types."""

    ETW = "etw"
    SYSMON = "sysmon"
    EVTX = "evtx"


# LLM Provider configuration
LLM_PROVIDER: LLMProvider = LLMProvider.MOCK
LLM_MODEL: str = "gpt-4o-mini"
LLM_BASE_URL: str | None = None
LLM_API_KEY: str | None = None

# Windows Event Source configuration
WINDOW_EVENT_SOURCES: list[EventSource] = [EventSource.SYSMON, EventSource.ETW]
SYSMON_LOG_PATH: str = "Microsoft-Windows-Sysmon/Operational"
ETW_SESSION_NAME: str = "SentinelX_ETW_Session"

# REA Graph configuration
REA_GRAPH_WINDOW_SECONDS: int = 300  # 5-minute temporal window
REA_MAX_NODES: int = 10000  # Maximum nodes before pruning
REA_MAX_EDGES: int = 50000  # Maximum edges before pruning

# Anomaly detection configuration
ANOMALY_CHECK_INTERVAL_SECONDS: int = 10
ANOMALY_SEVERITY_THRESHOLD: Literal["low", "medium", "high", "critical"] = "medium"

# Telemetry sensor configuration
SENSOR_BUFFER_SIZE: int = 1000
SENSOR_BATCH_SIZE: int = 50

# CLI configuration
CLI_REFRESH_RATE_HZ: int = 2
CLI_MAX_DISPLAY_EVENTS: int = 100