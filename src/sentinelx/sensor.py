"""Telemetry Sensor Layer: Ingests Windows ETW/Sysmon events into asyncio Queue."""

import asyncio
import random
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from typing import Any
from sentinelx.config import SENSOR_BUFFER_SIZE, SENSOR_BATCH_SIZE


# In-memory state for sensor
_sensor_task: asyncio.Task | None = None
_sensor_running: bool = False


async def start_telemetry_sensor(queue: asyncio.Queue) -> None:
    """
    Start the telemetry sensor, emitting typed Windows events into the queue.

    Uses mock backend on non-Windows; on Windows would use pywin32 ETW or evtx parser.
    """
    global _sensor_task, _sensor_running

    if _sensor_running:
        return

    _sensor_running = True

    async def sensor_loop():
        """Main sensor loop emitting mock events."""
        event_types = ["ProcessCreate", "FileWrite", "RegistryModify", "NetworkConnect"]
        process_names = ["cmd.exe", "powershell.exe", "notepad.exe", "svchost.exe", "explorer.exe"]
        file_paths = [
            r"C:\Users\test\document.txt",
            r"C:\Windows\Temp\temp.dll",
            r"C:\ProgramData\config.ini",
            r"C:\Users\Public\download.exe",
        ]
        registry_keys = [
            r"HKLM\Software\Microsoft\Windows\CurrentVersion\Run",
            r"HKCU\Software\Microsoft\Windows\CurrentVersion\Run",
        ]

        while _sensor_running:
            event_type = random.choice(event_types)
            proc_name = random.choice(process_names)
            proc_id = random.randint(1000, 9999)
            parent_id = random.randint(1000, 9999)

            event = {
                "timestamp": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
                "event_type": event_type,
                "source_name": "Sysmon",
                "details": {
                    "process_name": proc_name,
                    "process_id": proc_id,
                    "parent_process_name": "explorer.exe" if random.random() > 0.5 else "services.exe",
                    "parent_process_id": parent_id,
                },
            }

            if event_type == "FileWrite":
                event["details"]["file_path"] = random.choice(file_paths)
            elif event_type == "RegistryModify":
                event["details"]["registry_key"] = random.choice(registry_keys)
            elif event_type == "NetworkConnect":
                event["details"]["destination_ip"] = f"192.168.{random.randint(1, 255)}.{random.randint(1, 255)}"
                event["details"]["destination_port"] = random.choice([80, 443, 8080, 4444, 22])

            await queue.put(event)
            await asyncio.sleep(random.uniform(0.1, 0.5))

    _sensor_task = asyncio.create_task(sensor_loop())


async def stop_telemetry_sensor() -> None:
    """Stop the telemetry sensor."""
    global _sensor_task, _sensor_running

    _sensor_running = False
    if _sensor_task and not _sensor_task.done():
        _sensor_task.cancel()
        try:
            await _sensor_task
        except asyncio.CancelledError:
            pass
    _sensor_task = None


def parse_sysmon_xml(xml_string: str) -> dict[str, Any]:
    """
    Parse a Sysmon XML event into standardized event dict.

    Sysmon Event ID 1 = Process Create
    Sysmon Event ID 11 = File Create
    Sysmon Event ID 12/13/14 = Registry events
    Sysmon Event ID 3 = Network Connect
    """
    root = ET.fromstring(xml_string)

    # Check if XML has the Microsoft events namespace
    has_ns = "http://schemas.microsoft.com/win/2004/08/events/event" in xml_string
    ns = {"ns": "http://schemas.microsoft.com/win/2004/08/events/event"} if has_ns else {}
    prefix = "ns:" if has_ns else ""

    system = root.find(f"{prefix}System", ns)
    time_created = system.find(f"{prefix}TimeCreated", ns) if system is not None else None
    timestamp = time_created.get("SystemTime") if time_created is not None else datetime.now(timezone.utc).isoformat()

    # Extract EventID
    event_id_elem = system.find(f"{prefix}EventID", ns) if system is not None else None
    event_id = int(event_id_elem.text) if event_id_elem is not None else 1

    # Extract EventData
    event_data = root.find(f"{prefix}EventData", ns)
    data = {}
    if event_data is not None:
        for d in event_data.findall(f"{prefix}Data", ns):
            name = d.get("Name")
            if name:
                data[name] = d.text

    # Map Sysmon Event IDs to our event types
    if event_id == 1:  # Process Create
        return {
            "timestamp": timestamp,
            "event_type": "ProcessCreate",
            "source_name": "Sysmon",
            "details": {
                "process_name": data.get("Image", "").split("\\")[-1] if data.get("Image") else "unknown",
                "process_id": int(data.get("ProcessId", 0)),
                "parent_process_name": data.get("ParentImage", "").split("\\")[-1] if data.get("ParentImage") else "unknown",
                "parent_process_id": int(data.get("ParentProcessId", 0)),
            },
        }
    elif event_id == 11:  # File Create
        return {
            "timestamp": timestamp,
            "event_type": "FileWrite",
            "source_name": "Sysmon",
            "details": {
                "process_name": data.get("Image", "").split("\\")[-1] if data.get("Image") else "unknown",
                "process_id": int(data.get("ProcessId", 0)),
                "file_path": data.get("TargetFilename", ""),
            },
        }
    elif event_id == 3:  # Network Connect
        return {
            "timestamp": timestamp,
            "event_type": "NetworkConnect",
            "source_name": "Sysmon",
            "details": {
                "process_name": data.get("Image", "").split("\\")[-1] if data.get("Image") else "unknown",
                "process_id": int(data.get("ProcessId", 0)),
                "destination_ip": data.get("DestinationIp", ""),
                "destination_port": int(data.get("DestinationPort", 0)),
            },
        }
    else:
        # Generic fallback
        return {
            "timestamp": timestamp,
            "event_type": "Unknown",
            "source_name": "Sysmon",
            "details": data,
        }