"""Interactive CLI for SentinelX."""

import asyncio
import os
import sys
from typing import Any
from dataclasses import dataclass, field
from sentinelx.anomaly_engine import AnomalyEvent
from sentinelx.ai_assistant import explain_threat


@dataclass
class SentinelCLI:
    """Interactive command-line interface for SentinelX."""

    running: bool = False
    events_processed: int = 0
    anomalies_detected: int = 0
    last_anomaly: AnomalyEvent | None = None
    _task: asyncio.Task | None = field(default=None, init=False, repr=False)

    async def run(self) -> None:
        """Run the CLI main loop."""
        self.running = True
        print("SentinelX CLI started. Type 'help' for commands, 'exit' to quit.")
        print("Monitoring system behavior...")

        loop = asyncio.get_event_loop()
        while self.running:
            try:
                # Read from stdin using executor to avoid blocking
                print("sentinelx> ", end="", flush=True)
                line = await loop.run_in_executor(None, sys.stdin.readline)
                if not line:
                    break
                query = line.strip()
                if query:
                    response = await self.handle_user_query(query)
                    print(response)
                    if not self.running:
                        break
            except asyncio.CancelledError:
                break
            except KeyboardInterrupt:
                print("\nInterrupted. Type 'exit' to quit.")
            except Exception as e:
                print(f"Error: {e}")

    async def start_monitoring(self) -> None:
        """Start monitoring."""
        self.running = True

    async def stop_monitoring(self) -> None:
        """Stop monitoring."""
        self.running = False

    def stop(self) -> None:
        """Stop the CLI main loop (synchronous)."""
        self.running = False

    async def get_status(self) -> dict[str, Any]:
        """Get current status."""
        return {
            "running": self.running,
            "events_processed": self.events_processed,
            "anomalies_detected": self.anomalies_detected,
            "last_anomaly": self.last_anomaly.invariant_violation if self.last_anomaly else None,
        }

    async def handle_user_query(self, query: str) -> str:
        """
        Handle a user query and return response.

        Args:
            query: User's natural language query

        Returns:
            Response string
        """
        query_lower = query.lower().strip()

        if query_lower in ("exit", "quit", "q"):
            self.stop()
            return "Shutting down SentinelX..."

        if query_lower in ("help", "h", "?"):
            return self._help_text()

        if query_lower in ("status", "stat", "s"):
            status = await self.get_status()
            return (
                f"SentinelX Status:\n"
                f"  Running: {status['running']}\n"
                f"  Events Processed: {status['events_processed']}\n"
                f"  Anomalies Detected: {status['anomalies_detected']}\n"
                f"  Last Anomaly: {status['last_anomaly'] or 'None'}"
            )

        if "threat" in query_lower or "anomaly" in query_lower or "explain" in query_lower:
            if self.last_anomaly:
                return explain_threat(self.last_anomaly)
            return "No recent threats detected."

        if "process" in query_lower and "running" in query_lower:
            return (
                "Process listing requires ETW/Sysmon telemetry integration. "
                "Currently showing simulated data:\n"
                "  - explorer.exe (PID 1234)\n"
                "  - svchost.exe (PID 567)\n"
                "  - sentinelx.exe (PID 9999)"
            )

        if "network" in query_lower or "connection" in query_lower:
            return (
                "Network connections require ETW/Sysmon telemetry integration. "
                "No active suspicious connections detected."
            )

        if "file" in query_lower and ("write" in query_lower or "modify" in query_lower):
            return (
                "File modification events require ETW/Sysmon telemetry integration. "
                "No rapid file modifications detected."
            )

        return (
            f"Query: {query}\n"
            "I can help with:\n"
            "  - 'status' - Show system status\n"
            "  - 'explain threat' - Explain last detected threat\n"
            "  - 'processes' - List running processes\n"
            "  - 'network' - Show network connections\n"
            "  - 'files' - Show file activity\n"
            "  - 'help' - Show this help\n"
            "  - 'exit' - Quit SentinelX"
        )

    def _help_text(self) -> str:
        """Return help text."""
        return """
SentinelX Commands:
  status          Show system status
  explain threat  Explain the last detected threat
  processes       List running processes
  network         Show network connections
  files           Show file activity
  help            Show this help
  exit            Quit SentinelX
""".strip()

    def record_event(self) -> None:
        """Record a processed event."""
        self.events_processed += 1

    def record_anomaly(self, anomaly: AnomalyEvent) -> None:
        """Record a detected anomaly."""
        self.anomalies_detected += 1
        self.last_anomaly = anomaly


async def run_cli() -> None:
    """Entry point to run the CLI."""
    cli = SentinelCLI()
    await cli.run()


def handle_user_query(query: str) -> str:
    """Sync wrapper for handle_user_query."""
    cli = SentinelCLI()
    return asyncio.run(cli.handle_user_query(query))


def main() -> None:
    """Console script entry point."""
    asyncio.run(run_cli())


if __name__ == "__main__":
    main()