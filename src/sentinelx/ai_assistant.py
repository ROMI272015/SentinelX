"""AI Security Assistant: Generates plain-English threat explanations."""

from enum import Enum
from typing import Any
from dataclasses import dataclass
from sentinelx.anomaly_engine import AnomalyEvent


class LLMProvider(Enum):
    """Supported LLM providers."""
    MOCK = "mock"
    OPENAI = "openai"
    OLLAMA = "ollama"
    ANTHROPIC = "anthropic"
    NONE = "none"


# Current provider (defaults to mock for testing)
_current_provider: LLMProvider = LLMProvider.MOCK


def set_llm_provider(provider: str) -> None:
    """
    Set the LLM provider for threat explanations.

    Args:
        provider: One of "mock", "openai", "ollama", "anthropic", "none"
    """
    global _current_provider
    try:
        _current_provider = LLMProvider(provider.lower())
    except ValueError:
        raise ValueError(f"Unknown provider: {provider}. Valid: {[p.value for p in LLMProvider]}")


def _get_provider() -> LLMProvider:
    """Get current LLM provider."""
    return _current_provider


def _mock_explain(event: AnomalyEvent) -> str:
    """Mock LLM explanation for testing."""
    templates = {
        "untrusted_parent_shell": (
            "⚠️ **Security Alert: Untrusted Process Spawned Shell**\n\n"
            "An untrusted process ({parent}) launched a command shell ({child}). "
            "This is a common technique used by malware to execute commands on the system. "
            "The parent process may have been compromised or is itself malicious."
        ),
        "rapid_file_modification": (
            "🚨 **Critical Alert: Rapid File Modification Detected**\n\n"
            "A process ({process}) has rapidly modified {count} files across {dirs} directories "
            "in {time:.1f} seconds. This behavior is characteristic of ransomware encryption "
            "or data destruction attacks. Immediate investigation is recommended."
        ),
    }

    template = templates.get(event.invariant_violation, "Security anomaly detected: {summary}")

    # Extract details from attack_chain_summary
    summary = event.attack_chain_summary
    parent = "unknown"
    child = "unknown"
    process = "unknown"
    count = len(event.affected_resources)
    dirs = 1
    time = 0.0

    if "untrusted_parent_shell" in event.invariant_violation:
        # Parse parent and child from summary
        import re
        m = re.search(r"'([^']+)' \(PID [^)]+\) spawned shell '([^']+)'", summary)
        if m:
            parent, child = m.groups()
    elif "rapid_file_modification" in event.invariant_violation:
        import re
        m = re.search(r"Process '([^']+)' \(PID [^)]+\) modified (\d+) files across (\d+) directories in ([\d.]+)s", summary)
        if m:
            process, count, dirs, time = m.groups()
            count = int(count)
            dirs = int(dirs)
            time = float(time)

    return template.format(
        parent=parent,
        child=child,
        process=process,
        count=count,
        dirs=dirs,
        time=time,
        summary=summary,
    )


def _template_explain(event: AnomalyEvent) -> str:
    """Template-based explanation when no LLM is available."""
    severity_emoji = {
        "low": "ℹ️",
        "medium": "⚠️",
        "high": "🔴",
        "critical": "🚨",
    }
    emoji = severity_emoji.get(event.severity, "⚠️")

    lines = [
        f"{emoji} **Security Alert: {event.invariant_violation.replace('_', ' ').title()}**",
        f"",
        f"**Severity:** {event.severity.upper()}",
        f"**Summary:** {event.attack_chain_summary}",
    ]

    if event.affected_agents:
        lines.append(f"**Affected Processes:** {', '.join(event.affected_agents)}")
    if event.affected_resources:
        lines.append(f"**Affected Resources:** {', '.join(event.affected_resources[:5])}")
        if len(event.affected_resources) > 5:
            lines.append(f"  ... and {len(event.affected_resources) - 5} more")

    lines.extend([
        "",
        "**Recommended Actions:**",
        "1. Isolate the affected system from the network",
        "2. Investigate the process tree and parent-child relationships",
        "3. Check for persistence mechanisms (scheduled tasks, registry run keys)",
        "4. Scan affected files with updated antivirus definitions",
        "5. Review recent user activity and login events",
    ])

    return "\n".join(lines)


def explain_threat(event: AnomalyEvent) -> str:
    """
    Generate a plain-English threat explanation for an anomaly event.

    Args:
        event: AnomalyEvent from check_anomalies()

    Returns:
        Human-readable threat explanation
    """
    provider = _get_provider()

    if provider == LLMProvider.MOCK:
        return _mock_explain(event)
    elif provider == LLMProvider.NONE:
        return _template_explain(event)
    elif provider == LLMProvider.OPENAI:
        return _openai_explain(event)
    elif provider == LLMProvider.OLLAMA:
        return _ollama_explain(event)
    elif provider == LLMProvider.ANTHROPIC:
        return _anthropic_explain(event)

    return _template_explain(event)


def _openai_explain(event: AnomalyEvent) -> str:
    """OpenAI LLM explanation (placeholder - requires API key)."""
    # In production: call OpenAI API with structured prompt
    return _template_explain(event) + "\n\n*[OpenAI explanation - configure API key to enable]*"


def _ollama_explain(event: AnomalyEvent) -> str:
    """Ollama local LLM explanation (placeholder - requires Ollama server)."""
    # In production: call local Ollama API
    return _template_explain(event) + "\n\n*[Ollama explanation - start Ollama server to enable]*"


def _anthropic_explain(event: AnomalyEvent) -> str:
    """Anthropic LLM explanation (placeholder - requires API key)."""
    # In production: call Anthropic API
    return _template_explain(event) + "\n\n*[Anthropic explanation - configure API key to enable]*"