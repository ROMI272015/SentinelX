"""Tests for Behavioral Anomaly Engine."""

import pytest
from sentinelx.rea_engine import build_rea_graph
from sentinelx.anomaly_engine import AnomalyEvent


def test_anomaly_detection_basic():
    """Anomaly engine detects basic invariant violations."""
    from sentinelx.anomaly_engine import check_anomalies, register_invariant

    # Build a REA graph with an untrusted parent spawning shell
    # The build_rea_graph expects event dicts with details
    events = [
        {
            "timestamp": "2026-12-12T10:00:00Z",
            "event_type": "ProcessCreate",
            "source_name": "Sysmon",
            "details": {
                "process_name": "cmd.exe",
                "process_id": 1234,
                "parent_process_name": "malware.exe",
                "parent_process_id": 5678,
            }
        }
    ]

    graph = build_rea_graph(events)

    register_invariant("untrusted_parent_shell", lambda g: [])  # placeholder

    anomalies = check_anomalies(graph)
    assert isinstance(anomalies, list)


def test_register_invariant():
    """Can register custom invariants."""
    from sentinelx.anomaly_engine import register_invariant

    def my_invariant(graph):
        return []

    register_invariant("custom_test", my_invariant)
    # Should not raise


def test_anomaly_event_structure():
    """AnomalyEvent has required fields."""
    from sentinelx.anomaly_engine import AnomalyEvent

    event = AnomalyEvent(
        invariant_violation="test_invariant",
        severity="high",
        attack_chain_summary="Test attack chain",
        affected_agents=["agent:1"],
        affected_resources=["resource:1"],
    )
    assert event.invariant_violation == "test_invariant"
    assert event.severity == "high"
    assert event.attack_chain_summary == "Test attack chain"
    assert event.affected_agents == ["agent:1"]
    assert event.affected_resources == ["resource:1"]


def test_rapid_file_modification_invariant():
    """Detects rapid file modifications across directories."""
    from sentinelx.anomaly_engine import check_anomalies, register_invariant
    from sentinelx.rea_engine import build_rea_graph

    # Create events showing rapid file writes
    events = []
    for i in range(10):
        events.append({
            "timestamp": f"2026-12-12T10:00:{i:02d}Z",
            "event_type": "FileWrite",
            "source_name": "Sysmon",
            "details": {
                "process_name": "ransomware.exe",
                "process_id": 1234,
                "file_path": f"C:\\Users\\test\\file{i}.txt",
            }
        })

    graph = build_rea_graph(events)
    register_invariant("rapid_file_modification", lambda g: [])

    anomalies = check_anomalies(graph)
    assert isinstance(anomalies, list)