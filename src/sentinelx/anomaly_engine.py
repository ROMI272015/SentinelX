"""Behavioral Anomaly Engine: Detects invariant violations in REA graphs."""

from dataclasses import dataclass
from typing import Any, Callable
import networkx as nx


@dataclass
class AnomalyEvent:
    """Represents a detected anomaly in system behavior."""
    invariant_violation: str
    severity: str  # "low", "medium", "high", "critical"
    attack_chain_summary: str
    affected_agents: list[str]
    affected_resources: list[str]


# Registry of invariant check functions
_invariants: dict[str, Callable[[nx.DiGraph], list[AnomalyEvent]]] = {}


def register_invariant(name: str, check_fn: Callable[[nx.DiGraph], list[AnomalyEvent]]) -> None:
    """
    Register a custom invariant check function.

    Args:
        name: Unique identifier for the invariant
        check_fn: Function that takes a REA graph and returns list of AnomalyEvent
    """
    _invariants[name] = check_fn


def check_anomalies(graph: nx.DiGraph) -> list[AnomalyEvent]:
    """
    Evaluate REA graph against all registered invariants.

    Args:
        graph: REA graph from build_rea_graph()

    Returns:
        List of AnomalyEvent for each violation found
    """
    anomalies = []
    for name, check_fn in _invariants.items():
        try:
            result = check_fn(graph)
            anomalies.extend(result)
        except Exception:
            # Invariant check failed, skip it
            pass
    return anomalies


def _untrusted_parent_shell(graph: nx.DiGraph) -> list[AnomalyEvent]:
    """
    Detect untrusted parent process spawning shell executables.

    Looks for Event nodes of type ProcessCreate where:
    - Parent Agent is untrusted
    - Child Agent is a shell (cmd.exe, powershell.exe, bash, sh)
    """
    anomalies = []
    shells = {"cmd.exe", "powershell.exe", "pwsh.exe", "bash", "sh", "zsh", "fish"}

    for node, data in graph.nodes(data=True):
        if data.get("type") != "Event" or data.get("event_type") != "ProcessCreate":
            continue

        # Find parent agent (spawned relation)
        parent_agents = []
        for pred in graph.predecessors(node):
            pred_data = graph.nodes[pred]
            if pred_data.get("type") == "Agent" and graph[pred][node].get("relation") == "spawned":
                parent_agents.append(pred_data)

        # Find child agent (performs relation)
        child_agents = []
        for succ in graph.successors(node):
            succ_data = graph.nodes[succ]
            if succ_data.get("type") == "Agent" and graph[node][succ].get("relation") == "performs":
                child_agents.append(succ_data)

        for parent in parent_agents:
            for child in child_agents:
                child_name = child.get("name", "").lower()
                if child_name in shells:
                    # Check if parent is untrusted (heuristic: not a known system process)
                    parent_name = parent.get("name", "").lower()
                    trusted_parents = {"explorer.exe", "winlogon.exe", "services.exe", "svchost.exe", "lsass.exe"}
                    if parent_name not in trusted_parents:
                        anomalies.append(AnomalyEvent(
                            invariant_violation="untrusted_parent_shell",
                            severity="high",
                            attack_chain_summary=(
                                f"Untrusted process '{parent_name}' (PID {parent.get('pid', '?')}) "
                                f"spawned shell '{child_name}' (PID {child.get('pid', '?')})"
                            ),
                            affected_agents=[f"Agent:{parent_name}_{parent.get('pid', '?')}",
                                            f"Agent:{child_name}_{child.get('pid', '?')}"],
                            affected_resources=[],
                        ))
    return anomalies


def _rapid_file_modification(graph: nx.DiGraph) -> list[AnomalyEvent]:
    """
    Detect rapid file modifications across directories (ransomware-like behavior).

    Looks for Event nodes of type FileWrite where:
    - Same Agent writes to >5 files in <10 seconds
    - Files span multiple directories
    """
    anomalies = []

    # Group FileWrite events by agent
    agent_writes: dict[str, list[dict]] = {}

    for node, data in graph.nodes(data=True):
        if data.get("type") != "Event" or data.get("event_type") != "FileWrite":
            continue

        # Find the agent that performed this event
        agents = [pred for pred in graph.predecessors(node)
                  if graph.nodes[pred].get("type") == "Agent"
                  and graph[pred][node].get("relation") == "performs"]

        for agent in agents:
            agent_key = agent
            agent_data = graph.nodes[agent]
            if agent_key not in agent_writes:
                agent_writes[agent_key] = []
            agent_writes[agent_key].append({
                "timestamp": data.get("timestamp"),
                "file_path": data.get("details", {}).get("file_path", ""),
                "event_node": node,
            })

    # Check each agent for rapid modification
    for agent_key, writes in agent_writes.items():
        if len(writes) < 5:
            continue

        # Sort by timestamp
        writes.sort(key=lambda w: w["timestamp"].timestamp() if w["timestamp"] else 0)

        # Check time window
        if len(writes) >= 5:
            time_span = writes[-1]["timestamp"].timestamp() - writes[0]["timestamp"].timestamp()
            if time_span < 10:  # 5+ files in 10 seconds
                # Check multiple directories
                dirs = set()
                for w in writes:
                    path = w["file_path"]
                    if "\\" in path:
                        dirs.add("\\".join(path.split("\\")[:-1]))
                    elif "/" in path:
                        dirs.add("/".join(path.split("/")[:-1]))

                if len(dirs) > 1:
                    agent_data = graph.nodes[agent_key]
                    anomalies.append(AnomalyEvent(
                        invariant_violation="rapid_file_modification",
                        severity="critical",
                        attack_chain_summary=(
                            f"Process '{agent_data.get('name', '?')}' (PID {agent_data.get('pid', '?')}) "
                            f"modified {len(writes)} files across {len(dirs)} directories in {time_span:.1f}s"
                        ),
                        affected_agents=[agent_key],
                        affected_resources=[w["file_path"] for w in writes],
                    ))

    return anomalies


# Register built-in invariants
register_invariant("untrusted_parent_shell", _untrusted_parent_shell)
register_invariant("rapid_file_modification", _rapid_file_modification)