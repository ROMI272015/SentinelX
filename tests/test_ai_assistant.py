"""Tests for AI Security Assistant."""

import pytest
from sentinelx.anomaly_engine import AnomalyEvent


def test_ai_can_explain_threat():
    """AI assistant explains threat in plain English."""
    from sentinelx.ai_assistant import explain_threat, set_llm_provider

    event = AnomalyEvent(
        invariant_violation="untrusted_parent_shell",
        severity="high",
        attack_chain_summary="test",
        affected_agents=["agent:1"],
        affected_resources=["resource:1"],
    )
    set_llm_provider("mock")
    result = explain_threat(event)
    assert "untrusted process" in result.lower()
    assert "shell" in result.lower()


def test_set_llm_provider():
    """Can set LLM provider."""
    from sentinelx.ai_assistant import set_llm_provider

    # Should not raise for known providers
    set_llm_provider("mock")
    set_llm_provider("openai")
    set_llm_provider("ollama")
    set_llm_provider("anthropic")


def test_fallback_template_explanation():
    """Falls back to template when no LLM available."""
    from sentinelx.ai_assistant import explain_threat, set_llm_provider

    event = AnomalyEvent(
        invariant_violation="rapid_file_modification",
        severity="critical",
        attack_chain_summary="Process 'ransomware.exe' (PID 1234) modified 10 files across 3 directories in 5.0s",
        affected_agents=["agent:ransomware.exe_1234"],
        affected_resources=["C:\\Users\\test\\file1.txt"],
    )
    set_llm_provider("none")
    result = explain_threat(event)
    assert "rapid file modification" in result.lower()
    assert "ransomware.exe" in result.lower()


def test_explain_threat_structure():
    """Explanation includes key details."""
    from sentinelx.ai_assistant import explain_threat, set_llm_provider

    event = AnomalyEvent(
        invariant_violation="untrusted_parent_shell",
        severity="high",
        attack_chain_summary="Untrusted process 'malware.exe' (PID 5678) spawned shell 'cmd.exe' (PID 1234)",
        affected_agents=["agent:malware.exe_5678", "agent:cmd.exe_1234"],
        affected_resources=[],
    )
    set_llm_provider("mock")
    result = explain_threat(event)

    # Should mention the key elements
    assert "malware.exe" in result.lower()
    assert "cmd.exe" in result.lower()
    assert "spawned" in result.lower() or "spawn" in result.lower()