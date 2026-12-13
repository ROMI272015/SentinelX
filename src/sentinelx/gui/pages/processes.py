# src/sentinelx/gui/pages/processes.py
"""Processes page — plan Task 5."""
from sentinelx.gui.bridge import SentinelBridge
from sentinelx.gui.pages.base_data_page import DataPage


class ProcessesPage(DataPage):
    def __init__(self, bridge: SentinelBridge):
        columns = ["PID", "Name", "CPU %", "Memory (MB)", "Command Line", "Status"]
        super().__init__(bridge, "Processes", columns)

    def _on_refresh(self):
        # TODO: Query the sensor for a real process list; sample data for now.
        sample = [
            [1234, "explorer.exe", "2.5", "45.2", "C:\\Windows\\explorer.exe", "Running"],
            [5678, "chrome.exe", "15.3", "234.1", "C:\\Program Files\\Chrome\\chrome.exe", "Running"],
        ]
        self.model.set_data(sample)
