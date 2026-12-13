from PySide6.QtCore import QObject, Signal, QThread, QTimer
import asyncio
from sentinelx.cli import SentinelCLI


class SentinelBridge(QObject):
    status_updated = Signal(dict)
    anomaly_detected = Signal(dict)
    explanation_ready = Signal(str)
    error_occurred = Signal(str)
    monitoring_state_changed = Signal(bool)

    def __init__(self):
        super().__init__()
        self.cli = SentinelCLI()
        self._asyncio_thread = None
        self._asyncio_loop = None
        self._stopped = False  # Track whether _stop_asyncio_loop() was called
        self._status_timer = QTimer()
        self._status_timer.setInterval(2000)
        self._status_timer.timeout.connect(self._poll_status)
        # QTimer is GUI-thread-affine: start/stop it from a queued slot on this
        # (GUI) thread rather than from the asyncio worker thread.
        self.monitoring_state_changed.connect(self._on_monitoring_state_changed)
        self._start_asyncio_loop()

    def _start_asyncio_loop(self):
        self._asyncio_thread = QThread()
        self._asyncio_loop = asyncio.new_event_loop()
        self._asyncio_thread.run = lambda: self._asyncio_loop.run_forever()
        self._asyncio_thread.start()

    def _stop_asyncio_loop(self):
        if self._stopped:
            return
        self._stopped = True
        if self._asyncio_loop:
            self._asyncio_loop.call_soon_threadsafe(self._asyncio_loop.stop)
        if self._asyncio_thread:
            self._asyncio_thread.quit()
            self._asyncio_thread.wait()

    def __del__(self):
        # Non-deterministic: best-effort cleanup only; prefer explicit
        # _stop_asyncio_loop() / task-done() pattern.
        try:
            if self._asyncio_loop and not self._asyncio_loop.is_closed():
                self._asyncio_loop.call_soon_threadsafe(self._asyncio_loop.stop)
            if self._asyncio_thread and not self._stopped:
                self._asyncio_thread.quit()
                try:
                    self._asyncio_thread.wait()
                except Exception:
                    pass
        except (AttributeError, RuntimeError):
            pass

    async def start_monitoring(self):
        await self.cli.start_monitoring()
        self.monitoring_state_changed.emit(True)

    async def stop_monitoring(self):
        await self.cli.stop_monitoring()
        self.monitoring_state_changed.emit(False)

    def _on_monitoring_state_changed(self, running: bool):
        """GUI-thread slot: QTimer lives on this thread, so only this slot
        may call start()/stop() on it."""
        if running:
            self._status_timer.start()
        else:
            self._status_timer.stop()

    async def query_ai(self, prompt: str) -> str:
        try:
            result = await self.cli.handle_user_query(prompt)
            self.explanation_ready.emit(result)
            return result
        except Exception as e:
            self.error_occurred.emit(str(e))
            raise

    def _poll_status(self):
        async def _get_status():
            return await self.cli.get_status()
        future = asyncio.run_coroutine_threadsafe(_get_status(), self._asyncio_loop)
        future.add_done_callback(lambda f: self._emit_status_updated(f))

    def _emit_status_updated(self, future):
        try:
            self.status_updated.emit(future.result())
        except Exception:
            pass

    def get_status(self):
        # Synchronous fallback for initial load
        try:
            return asyncio.run_coroutine_threadsafe(self.cli.get_status(), self._asyncio_loop).result(timeout=5)
        except Exception:
            return {"running": False, "events_processed": 0, "anomalies_detected": 0}

    def record_anomaly(self, anomaly_data: dict):
        self.anomaly_detected.emit(anomaly_data)

    def save_config(self, config: dict):
        # TODO: Persist config to file; plan deviation — config persistence not yet implemented
        pass
