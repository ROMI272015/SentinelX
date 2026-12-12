"""REA Security Engine: Maps Windows events to Resource-Event-Agent graph."""

import networkx as nx
from datetime import datetime, timezone
from typing import Any
from sentinelx.config import REA_MAX_NODES, REA_MAX_EDGES


def _parse_timestamp(ts: str) -> datetime:
    """Parse ISO timestamp string to datetime (UTC)."""
    return datetime.fromisoformat(ts.replace("Z", "+00:00"))


def _node_key(node_type: str, identifier: str) -> str:
    """Generate unique node key."""
    return f"{node_type}:{identifier}"


def build_rea_graph(events: list[dict[str, Any]]) -> nx.DiGraph:
    """
    Build a REA (Resource-Event-Agent) graph from Windows event data.

    Nodes:
    - Agent: processes, users, services (actors)
    - Event: actions (ProcessCreate, FileWrite, etc.)
    - Resource: files, registry keys, network endpoints (objects acted upon)

    Edges:
    - Agent --performs--> Event
    - Event --targets--> Resource
    - Event --spawned_by--> Event (parent process)
    """
    graph = nx.DiGraph()

    for event in events:
        ts = _parse_timestamp(event["timestamp"])
        event_type = event["event_type"]
        source = event["source_name"]
        details = event.get("details", {})

        # Create Event node
        event_id = f"{event_type}_{details.get('process_id', 0)}_{ts.isoformat()}"
        event_key = _node_key("Event", event_id)
        graph.add_node(
            event_key,
            type="Event",
            event_type=event_type,
            timestamp=ts,
            source=source,
            details=details,
        )

        # Agent (process) - the actor
        proc_name = details.get("process_name", "unknown")
        proc_id = details.get("process_id", 0)
        agent_key = _node_key("Agent", f"{proc_name}_{proc_id}")
        if not graph.has_node(agent_key):
            graph.add_node(agent_key, type="Agent", name=proc_name, pid=proc_id)

        # Agent performs Event
        graph.add_edge(agent_key, event_key, relation="performs")

        # Parent process (spawned_by relationship)
        parent_name = details.get("parent_process_name")
        parent_id = details.get("parent_process_id")
        if parent_name and parent_id:
            parent_key = _node_key("Agent", f"{parent_name}_{parent_id}")
            if not graph.has_node(parent_key):
                graph.add_node(parent_key, type="Agent", name=parent_name, pid=parent_id)
            graph.add_edge(parent_key, event_key, relation="spawned")

        # Resource (file, registry, network)
        if event_type == "FileWrite" and "file_path" in details:
            resource_key = _node_key("Resource", details["file_path"])
            if not graph.has_node(resource_key):
                graph.add_node(resource_key, type="Resource", name=details["file_path"])
            graph.add_edge(event_key, resource_key, relation="targets")

        elif event_type == "RegistryModify" and "registry_key" in details:
            resource_key = _node_key("Resource", details["registry_key"])
            if not graph.has_node(resource_key):
                graph.add_node(resource_key, type="Resource", name=details["registry_key"])
            graph.add_edge(event_key, resource_key, relation="targets")

        elif event_type == "NetworkConnect" and "destination_ip" in details:
            dest = f"{details['destination_ip']}:{details.get('destination_port', '')}"
            resource_key = _node_key("Resource", dest)
            if not graph.has_node(resource_key):
                graph.add_node(resource_key, type="Resource", name=dest)
            graph.add_edge(event_key, resource_key, relation="targets")

    # Enforce bounded windowing (anti-goal: no OOM)
    if graph.number_of_nodes() > REA_MAX_NODES:
        # Prune oldest event nodes and their associated orphaned Agent/Resource nodes
        event_nodes = [
            (n, d["timestamp"]) for n, d in graph.nodes(data=True)
            if d.get("type") == "Event"
        ]
        event_nodes.sort(key=lambda x: x[1])
        excess = graph.number_of_nodes() - REA_MAX_NODES
        # Remove oldest events until under limit
        for node, _ in event_nodes[:excess]:
            if graph.has_node(node):
                graph.remove_node(node)
        # Clean up orphaned nodes (Agents/Resources with no edges)
        for node, data in list(graph.nodes(data=True)):
            if data.get("type") in ("Agent", "Resource") and graph.degree(node) == 0:
                graph.remove_node(node)

    if graph.number_of_edges() > REA_MAX_EDGES:
        # Prune oldest edges
        edges = list(graph.edges())
        excess = graph.number_of_edges() - REA_MAX_EDGES
        for u, v in edges[:excess]:
            if graph.has_edge(u, v):
                graph.remove_edge(u, v)

    return graph


def add_temporal_window(graph: nx.DiGraph, seconds: int) -> nx.DiGraph:
    """
    Return a subgraph containing only events within the last `seconds`
    anchored to the latest event timestamp in the graph.

    Also prunes Agent/Resource nodes that have no remaining edges to Events
    within the window (anti-goal: bounded windowing, no OOM).
    """
    if graph.number_of_nodes() == 0:
        return graph

    # Find latest event timestamp
    event_timestamps = [
        d["timestamp"] for n, d in graph.nodes(data=True)
        if d.get("type") == "Event" and "timestamp" in d
    ]
    if not event_timestamps:
        return graph

    latest_ts = max(event_timestamps)
    cutoff = latest_ts.timestamp() - seconds

    # Nodes to keep: Events within window + connected Agents/Resources
    nodes_to_keep = set()
    for node, data in graph.nodes(data=True):
        if data.get("type") == "Event":
            ts = data.get("timestamp")
            if ts and ts.timestamp() >= cutoff:
                nodes_to_keep.add(node)

    # Keep Agent/Resource nodes that have edges to kept Events
    for node in list(nodes_to_keep):
        for pred in graph.predecessors(node):
            nodes_to_keep.add(pred)
        for succ in graph.successors(node):
            nodes_to_keep.add(succ)

    return graph.subgraph(nodes_to_keep).copy()