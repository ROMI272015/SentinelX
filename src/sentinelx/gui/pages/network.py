# src/sentinelx/gui/pages/network.py
"""Network connections page — plan Task 5."""
from sentinelx.gui.bridge import SentinelBridge
from sentinelx.gui.pages.base_data_page import DataPage


class NetworkPage(DataPage):
    def __init__(self, bridge: SentinelBridge):
        columns = ["PID", "Process", "Local Address", "Remote Address", "State"]
        super().__init__(bridge, "Network Connections", columns)

    def _on_refresh(self):
        sample = [
            [1234, "chrome.exe", "192.168.1.100:54321", "142.250.190.46:443", "ESTABLISHED"],
            [5678, "python.exe", "0.0.0.0:8080", "0.0.0.0:0", "LISTENING"],
        ]
        self.model.set_data(sample)
