"""
Main debugger class for RealitySync.

Orchestrates all capture modules and manages the debug session lifecycle.
"""

import asyncio
import json
import signal
from datetime import datetime
from pathlib import Path
from typing import Optional, Callable, Any

from .config import DebugConfig
from .capture.browser import BrowserManager
from .capture.events import EventCapture
from .capture.console import ConsoleCapture
from .capture.network import NetworkCapture
from .capture.websocket import WebSocketCapture
from .output.manifest import ManifestGenerator
from .output.timeline import TimelineBuilder
from .output.report import ReportGenerator
from .storage.manager import StorageManager
from .schemas.models import UserInputEvent, ConsoleLogEntry


class RealitySyncDebugger:
    """
    Main debugger that coordinates all capture and output modules.

    Usage:
        config = DebugConfig(target_url="http://localhost:5173")
        debugger = RealitySyncDebugger(config)
        await debugger.start()
        # User interacts with the browser...
        await debugger.stop()
    """

    def __init__(self, config: DebugConfig):
        """
        Initialize the debugger.

        Args:
            config: Debug configuration
        """
        self.config = config
        self.session_id = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.session_dir: Optional[Path] = None
        self._is_running = False
        self._stop_event: Optional[asyncio.Event] = None

        # Managers
        self.storage = StorageManager(config.session_dir, config.storage)

        # Capture modules (initialized in start())
        self.browser: Optional[BrowserManager] = None
        self.events: Optional[EventCapture] = None
        self.console: Optional[ConsoleCapture] = None
        self.network: Optional[NetworkCapture] = None
        self.websocket: Optional[WebSocketCapture] = None

        # Output modules
        self.timeline: Optional[TimelineBuilder] = None
        self.manifest_gen: Optional[ManifestGenerator] = None
        self.report_gen: Optional[ReportGenerator] = None

        # Error screenshot counter
        self._error_screenshot_count = 0

    @property
    def is_running(self) -> bool:
        """Check if debug session is active."""
        return self._is_running

    async def start(self) -> None:
        """
        Start the debug session.

        Creates session directory, launches browser, and begins capturing.
        """
        if self._is_running:
            raise RuntimeError("Debugger is already running")

        # Cleanup old sessions first
        self.storage.auto_cleanup()

        # Create session directory
        self.session_dir = self.storage.create_session_dir(self.session_id)
        print(f"\n[RealitySync] Session started: {self.session_id}")
        print(f"[RealitySync] Output directory: {self.session_dir}")

        # Initialize browser manager
        self.browser = BrowserManager(self.config, self.session_dir)

        # Initialize capture modules
        self.events = EventCapture(
            self.browser.get_elapsed_ms,
            self.browser.get_video_frame,
        )
        self.console = ConsoleCapture(
            self.browser.get_elapsed_ms,
            self.browser.get_video_frame,
            self.session_dir / "screenshots",
        )
        self.network = NetworkCapture(
            self.browser.get_elapsed_ms,
            self.browser.get_video_frame,
        )
        self.websocket = WebSocketCapture(
            self.browser.get_elapsed_ms,
            self.browser.get_video_frame,
        )

        # Initialize output modules
        self.timeline = TimelineBuilder(fps=self.config.video.fps)
        self.manifest_gen = ManifestGenerator(
            self.config, self.session_id, self.session_dir
        )
        self.report_gen = ReportGenerator(self.session_dir)

        # Set up error screenshot callback
        self.console.set_error_callback(self._on_console_error)

        # Start browser with video recording
        page = await self.browser.start()

        # Attach capture modules to page
        await self.console.attach(page)
        await self.network.attach(page)
        await self.websocket.attach(page)

        # Inject event listeners
        await self.browser.inject_event_listeners(self._handle_browser_event)

        # Navigate to target URL
        print(f"[RealitySync] Navigating to: {self.config.target_url}")
        await self.browser.navigate(self.config.target_url)

        self._is_running = True
        self._stop_event = asyncio.Event()

        print(f"[RealitySync] Recording started. Press ESC in browser or Ctrl+C to stop.")
        print(f"[RealitySync] Max duration: {self.config.duration_seconds} seconds")

    def _handle_browser_event(self, event_type: str, data: dict[str, Any]) -> None:
        """
        Handle events from browser JavaScript.

        Args:
            event_type: Type of event (click, keyboard, scroll, etc.)
            data: Event data
        """
        if self.events:
            self.events.handle_event(event_type, data)

    async def _on_console_error(self, log: ConsoleLogEntry) -> None:
        """
        Handle console error - take screenshot.

        Args:
            log: Console error log entry
        """
        if not self.browser or not self.config.capture.screenshots_on_error:
            return

        self._error_screenshot_count += 1
        try:
            await self.browser.take_screenshot(f"error_{self._error_screenshot_count:03d}")
        except Exception as e:
            print(f"[RealitySync] Failed to capture error screenshot: {e}")

    async def wait_for_stop(self) -> None:
        """
        Wait for user to stop the session.

        Monitors for ESC key or Ctrl+C, and enforces duration limit.
        """
        if not self._is_running or not self._stop_event:
            return

        # Set up signal handler for Ctrl+C
        def signal_handler():
            if self._stop_event:
                self._stop_event.set()

        try:
            loop = asyncio.get_event_loop()
            loop.add_signal_handler(signal.SIGINT, signal_handler)
        except (NotImplementedError, ValueError):
            # Signal handlers not supported on Windows in some cases
            pass

        # Wait for stop event or timeout
        try:
            await asyncio.wait_for(
                self._stop_event.wait(),
                timeout=self.config.duration_seconds,
            )
        except asyncio.TimeoutError:
            print(f"\n[RealitySync] Duration limit reached ({self.config.duration_seconds}s)")

    def request_stop(self) -> None:
        """Request the debug session to stop."""
        if self._stop_event:
            self._stop_event.set()

    async def stop(self) -> Path:
        """
        Stop the debug session and save all data.

        Returns:
            Path to session directory with all saved files
        """
        if not self._is_running:
            raise RuntimeError("Debugger is not running")

        print("\n[RealitySync] Stopping session...")
        self._is_running = False

        # Get final elapsed time
        duration_ms = self.browser.get_elapsed_ms() if self.browser else 0

        # Stop browser and get saved files
        saved_files = {}
        if self.browser:
            saved_files = await self.browser.stop()

        # Build timeline from all captured data
        if self.timeline:
            # Add user events
            if self.events:
                for event in self.events.get_events():
                    self.timeline.add_user_event(event)

            # Add console logs
            if self.console:
                for log in self.console.get_logs():
                    self.timeline.add_console_log(log)

            # Add network traffic
            if self.network:
                for req in self.network.get_requests():
                    self.timeline.add_network_request(req)
                for resp in self.network.get_responses():
                    self.timeline.add_network_response(resp)

            # Add WebSocket data
            if self.websocket:
                for conn in self.websocket.get_connections():
                    self.timeline.add_websocket_connection(conn)
                    for msg in conn.messages:
                        self.timeline.add_websocket_message(conn.url, msg)

        # Save all data files
        files_map = {}

        if saved_files.get("video"):
            # Resolve both paths to absolute to avoid relative_to() errors
            video_path = Path(saved_files["video"]).resolve()
            session_path = self.session_dir.resolve()
            files_map["video"] = str(video_path.relative_to(session_path))

        if saved_files.get("trace"):
            trace_path = Path(saved_files["trace"]).resolve()
            session_path = self.session_dir.resolve()
            files_map["trace"] = str(trace_path.relative_to(session_path))

        # Save events
        if self.events:
            events_path = self.session_dir / "events.json"
            with open(events_path, "w", encoding="utf-8") as f:
                json.dump(self.events.to_json_data(), f, indent=2, ensure_ascii=False)
            files_map["events"] = "events.json"
            print(f"[RealitySync] Saved: events.json ({len(self.events.get_events())} events)")

        # Save console logs
        if self.console:
            console_path = self.session_dir / "console.json"
            with open(console_path, "w", encoding="utf-8") as f:
                json.dump(self.console.to_json_data(), f, indent=2, ensure_ascii=False)
            files_map["console"] = "console.json"
            print(f"[RealitySync] Saved: console.json ({len(self.console.get_logs())} logs)")

        # Save network traffic
        if self.network:
            network_path = self.session_dir / "network.json"
            with open(network_path, "w", encoding="utf-8") as f:
                json.dump(self.network.to_json_data(), f, indent=2, ensure_ascii=False)
            files_map["network"] = "network.json"
            print(f"[RealitySync] Saved: network.json ({len(self.network.get_requests())} requests)")

        # Save WebSocket data
        if self.websocket:
            ws_path = self.session_dir / "websocket.json"
            with open(ws_path, "w", encoding="utf-8") as f:
                json.dump(self.websocket.to_json_data(), f, indent=2, ensure_ascii=False)
            files_map["websocket"] = "websocket.json"
            print(f"[RealitySync] Saved: websocket.json ({len(self.websocket.get_connections())} connections)")

        # Save timeline
        if self.timeline:
            timeline_path = self.session_dir / "timeline.json"
            self.timeline.save(timeline_path)
            files_map["timeline"] = "timeline.json"
            print(f"[RealitySync] Saved: timeline.json ({len(self.timeline.entries)} entries)")

        # Generate and save manifest
        if self.manifest_gen:
            manifest = self.manifest_gen.generate(
                duration_ms=duration_ms,
                files=files_map,
                event_summary=self.events.get_summary() if self.events else {},
                console_summary=self.console.get_summary() if self.console else {},
                network_summary=self.network.get_summary() if self.network else {},
                websocket_summary=self.websocket.get_summary() if self.websocket else {},
            )
            self.manifest_gen.save(manifest)
            print(f"[RealitySync] Saved: manifest.json")

            # Generate and save report
            if self.report_gen:
                console_errors = self.console.get_errors() if self.console else []
                failed_requests = self.network.get_failed_requests() if self.network else []
                report_content = self.report_gen.generate(
                    manifest, console_errors, failed_requests
                )
                self.report_gen.save(report_content)
                print(f"[RealitySync] Saved: report.md")

        print(f"\n[RealitySync] Session complete!")
        print(f"[RealitySync] All data saved to: {self.session_dir}")
        print(f"\n[Next Step] Ask Claude Code to analyze this session:")
        print(f'  "현재 프로젝트의 .debug_sessions/{self.session_id} 폴더를 분석해줘"')

        return self.session_dir

    async def run(self) -> Path:
        """
        Run a complete debug session (start, wait, stop).

        Convenience method that handles the full lifecycle.

        Returns:
            Path to session directory
        """
        await self.start()
        await self.wait_for_stop()
        return await self.stop()
