"""Tests for the REA Security Engine (Task 2)."""

import pytest

from sentinelx.rea_engine import build_rea_graph, add_temporal_window


def test_rea_graph_creation():
    """Empty event list produces a valid (empty) REA graph."""
    events = []
    result = build_rea_graph(events)
    assert result is not None


def test_rea_graph_is_networkx_digraph():
    """The graph returned is a networkx DiGraph."""
    import networkx as nx
    result = build_rea_graph([])
    assert isinstance(result, nx.DiGraph)


def test_rea_graph_maps_process_event():
    """A ProcessCreate event maps to Agent->Event->Resource chain."""
    events = [
        {
            "timestamp": "2026-12-12T10:00:00Z",
            "event_type": "ProcessCreate",
            "source_name": "Sysmon",
            "details": {
                "process_name": "cmd.exe",
                "process_id": 1234,
                "parent_process_name": "explorer.exe",
                "parent_process_id": 5678,
            },
        },
        {
            "timestamp": "2026-12-12T10:00:01Z",
            "event_type": "FileWrite",
            "source_name": "Sysmon",
            "details": {
                "process_name": "cmd.exe",
                "process_id": 1234,
                "file_path": "C:\\Users\\test\\document.txt",
            },
        },
    ]
    graph = build_rea_graph(events)
    # Agents (processes), Events (actions), Resources (files) are node types
    agent_nodes = [n for n, d in graph.nodes(data=True) if d.get("type") == "Agent"]
    event_nodes = [n for n, d in graph.nodes(data=True) if d.get("type") == "Event"]
    resource_nodes = [n for n, d in graph.nodes(data=True) if d.get("type") == "Resource"]
    assert len(agent_nodes) >= 2   # cmd.exe, explorer.exe
    assert len(event_nodes) >= 2   # ProcessCreate, FileWrite
    assert len(resource_nodes) >= 1  # document.txt
    # Agent -> Event -> Resource chain exists
    assert len(graph.edges) >= 2


def test_rea_graph_temporal_window_prunes_old_events():
    """Events older than the window seconds are pruned from the graph."""
    events = [
        {
            "timestamp": "2026-12-12T10:00:00Z",
            "event_type": "FileWrite",
            "source_name": "Sysmon",
            "details": {"process_name": "app.exe", "file_path": "C:\\old.txt"},
        },
        {
            "timestamp": "2026-12-12T10:05:00Z",
            "event_type": "FileWrite",
            "source_name": "Sysmon",
            "details": {"process_name": "app.exe", "file_path": "C:\\new.txt"},
        },
    ]
    graph = build_rea_graph(events)
    # Window anchored at the latest event (10:05): only events within 60s survive
    windowed = add_temporal_window(graph, seconds=60)
    files = [n for n, d in windowed.nodes(data=True)
             if d.get("type") == "Resource" and "old" in str(n).lower()]
    assert len(files) == 0  # old.txt is outside the 60s window


def test_rea_graph_bounded_by_max_nodes():
    """Graph must never exceed REA_MAX_NODES (bounded windowing anti-goal: OOM)."""
    from sentinelx.config import REA_MAX_NODES
    events = [
        {
            "timestamp": f"2026-12-12T10:00:{i % 60:02d}Z",
            "event_type": "FileWrite",
            "source_name": "Sysmon",
            "details": {"process_name": f"proc{i}.exe", "file_path": f"C:\\f{i}.txt"},
        }
        for i in range(REA_MAX_NODES + 100)
    ]
    graph = build_rea_graph(events)
    assert graph.number_of_nodes() <= REA_MAX_NODES