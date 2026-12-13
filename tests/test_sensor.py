"""Tests for the Telemetry Sensor Layer (Task 3)."""

import asyncio
import pytest

from sentinelx.sensor import start_telemetry_sensor, stop_telemetry_sensor


@pytest.mark.asyncio
async def test_sensor_can_start_and_stop():
    """Sensor starts and stops without error."""
    queue = asyncio.Queue()
    task = asyncio.create_task(start_telemetry_sensor(queue))
    await asyncio.sleep(0.1)
    task.cancel()
    try:
        await task
    except asyncio.CancelledError:
        pass
    await stop_telemetry_sensor()


@pytest.mark.asyncio
async def test_sensor_emits_typed_events():
    """Sensor yields typed event dicts into the asyncio Queue."""
    queue = asyncio.Queue()
    task = asyncio.create_task(start_telemetry_sensor(queue))
    try:
        # Wait for at least one event (using mock backend)
        event = await asyncio.wait_for(queue.get(), timeout=1.0)
        assert "timestamp" in event
        assert "event_type" in event
        assert "source_name" in event
        assert "details" in event
        assert event["event_type"] in (
            "ProcessCreate", "FileWrite", "RegistryModify", "NetworkConnect"
        )
    finally:
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass
        await stop_telemetry_sensor()


@pytest.mark.asyncio
async def test_sensor_supports_sysmon_xml_stream():
    """Sensor can parse Sysmon XML stream as fallback."""
    from sentinelx.sensor import parse_sysmon_xml
    xml_event = '''<Event><System><EventID>1</EventID><TimeCreated SystemTime="2026-12-12T10:00:00.000Z"/></System><EventData><Data Name="Image">C:\\Windows\\System32\\cmd.exe</Data><Data Name="ProcessId">1234</Data><Data Name="ParentImage">C:\\Windows\\explorer.exe</Data><Data Name="ParentProcessId">5678</Data></EventData></Event>'''
    parsed = parse_sysmon_xml(xml_event)
    assert parsed["event_type"] == "ProcessCreate"
    assert parsed["details"]["process_name"] == "cmd.exe"
    assert parsed["details"]["process_id"] == 1234
    assert parsed["details"]["parent_process_name"] == "explorer.exe"


@pytest.mark.asyncio
async def test_sensor_multiple_event_types():
    """Sensor emits different event types."""
    queue = asyncio.Queue()
    task = asyncio.create_task(start_telemetry_sensor(queue))
    try:
        event_types = set()
        for _ in range(10):
            event = await asyncio.wait_for(queue.get(), timeout=0.5)
            event_types.add(event["event_type"])
        assert len(event_types) >= 2  # At least 2 different types in mock
    finally:
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass
        await stop_telemetry_sensor()