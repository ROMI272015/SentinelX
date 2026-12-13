# src/sentinelx/gui/__main__.py
"""Entry point for SentinelX GUI — plan Task 8."""
import sys
from PySide6.QtWidgets import QApplication
from sentinelx.gui.bridge import SentinelBridge
from sentinelx.gui.main_window import MainWindow


def main():
    """Main application entry point."""
    app = QApplication(sys.argv)

    # Initialize Bridge
    bridge = SentinelBridge()

    # Initialize Main Window
    window = MainWindow(bridge)
    window.show()

    try:
        exit_code = app.exec()
    finally:
        # Cleanup bridge thread
        bridge._stop_asyncio_loop()

    return exit_code


if __name__ == "__main__":
    sys.exit(main())
