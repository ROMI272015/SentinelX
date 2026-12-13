# src/sentinelx/gui/pages/files.py
"""File activity page — plan Task 5."""
from sentinelx.gui.bridge import SentinelBridge
from sentinelx.gui.pages.base_data_page import DataPage


class FilesPage(DataPage):
    def __init__(self, bridge: SentinelBridge):
        columns = ["Process", "Path", "Operation", "Time", "Result"]
        super().__init__(bridge, "File Activity", columns)

    def _on_refresh(self):
        sample = [
            ["notepad.exe", "C:\\Users\\test\\document.txt", "Read", "10:30:15", "Success"],
            ["malware.exe", "C:\\Windows\\System32\\config\\SAM", "Write", "10:30:20", "Blocked"],
        ]
        self.model.set_data(sample)
