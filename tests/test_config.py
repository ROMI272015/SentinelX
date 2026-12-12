def test_project_scaffold_exists():
    import os
    assert os.path.exists("pyproject.toml")


def test_config_module_imports():
    from sentinelx.config import (
        LLM_PROVIDER,
        WINDOW_EVENT_SOURCES,
        REA_GRAPH_WINDOW_SECONDS,
        LLMProvider,
        EventSource,
    )
    assert LLM_PROVIDER == LLMProvider.MOCK
    assert EventSource.SYSMON in WINDOW_EVENT_SOURCES
    assert REA_GRAPH_WINDOW_SECONDS == 300


def test_llm_provider_enum():
    from sentinelx.config import LLMProvider
    assert LLMProvider.OPENAI.value == "openai"
    assert LLMProvider.OLLAMA.value == "ollama"
    assert LLMProvider.ANTHROPIC.value == "anthropic"
    assert LLMProvider.MOCK.value == "mock"


def test_event_source_enum():
    from sentinelx.config import EventSource
    assert EventSource.ETW.value == "etw"
    assert EventSource.SYSMON.value == "sysmon"
    assert EventSource.EVTX.value == "evtx"