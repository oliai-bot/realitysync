"""
Browser console capture for RealitySync Debugger.

Captures all console output including logs, warnings, errors,
and their stack traces for debugging.
"""

import asyncio
import inspect
from typing import Callable, Optional, Union, Awaitable
from pathlib import Path

from playwright.async_api import Page, ConsoleMessage

from ..schemas.models import ConsoleLevel, ConsoleLogEntry


class ConsoleCapture:
    """
    Captures browser console output with context.

    Logs include the source location, arguments, and stack traces
    for errors to enable precise debugging.
    """

    def __init__(
        self,
        get_elapsed_ms: Callable[[], float],
        get_video_frame: Callable[[], int],
        screenshot_dir: Optional[Path] = None,
    ):
        """
        Initialize console capture.

        Args:
            get_elapsed_ms: Function to get elapsed time in ms
            get_video_frame: Function to get current video frame number
            screenshot_dir: Directory for error screenshots
        """
        self.get_elapsed_ms = get_elapsed_ms
        self.get_video_frame = get_video_frame
        self.screenshot_dir = screenshot_dir
        self.logs: list[ConsoleLogEntry] = []
        self._log_count = 0
        self._page: Optional[Page] = None
        self._on_error_callback: Optional[Union[
            Callable[[ConsoleLogEntry], None],
            Callable[[ConsoleLogEntry], Awaitable[None]]
        ]] = None

    def set_error_callback(
        self,
        callback: Union[
            Callable[[ConsoleLogEntry], None],
            Callable[[ConsoleLogEntry], Awaitable[None]]
        ]
    ) -> None:
        """Set callback for console errors (for screenshots)."""
        self._on_error_callback = callback

    def _invoke_callback(self, log_entry: ConsoleLogEntry) -> None:
        """
        Invoke error callback, handling both sync and async callbacks.

        Args:
            log_entry: The console log entry to pass to the callback
        """
        if not self._on_error_callback:
            return

        # Check if callback is async
        if inspect.iscoroutinefunction(self._on_error_callback):
            # Create task to run async callback without blocking
            asyncio.create_task(self._on_error_callback(log_entry))
        else:
            # Call sync callback directly
            self._on_error_callback(log_entry)

    def _generate_id(self) -> str:
        """Generate unique log ID."""
        self._log_count += 1
        return f"log_{self._log_count:04d}"

    def _map_level(self, msg_type: str) -> ConsoleLevel:
        """Map Playwright message type to ConsoleLevel."""
        mapping = {
            "log": ConsoleLevel.LOG,
            "info": ConsoleLevel.INFO,
            "warning": ConsoleLevel.WARN,
            "error": ConsoleLevel.ERROR,
            "debug": ConsoleLevel.DEBUG,
            "trace": ConsoleLevel.DEBUG,
            "dir": ConsoleLevel.LOG,
            "dirxml": ConsoleLevel.LOG,
            "table": ConsoleLevel.LOG,
            "count": ConsoleLevel.LOG,
            "timeEnd": ConsoleLevel.LOG,
            "assert": ConsoleLevel.ERROR,
        }
        return mapping.get(msg_type.lower(), ConsoleLevel.LOG)

    async def attach(self, page: Page) -> None:
        """
        Attach console listener to page.

        Args:
            page: Playwright page instance
        """
        self._page = page
        page.on("console", self._handle_console)
        page.on("pageerror", self._handle_page_error)

    async def _handle_console(self, msg: ConsoleMessage) -> None:
        """Handle console message event."""
        level = self._map_level(msg.type)
        timestamp_ms = self.get_elapsed_ms()
        video_frame = self.get_video_frame()

        # Get location info
        location = msg.location
        source = location.get("url", "") if location else ""
        line_number = location.get("lineNumber") if location else None

        # Get message args
        args = []
        try:
            for arg in msg.args:
                try:
                    # Try to get JSON value
                    value = await arg.json_value()
                    args.append(value)
                except Exception:
                    # Fall back to string representation
                    args.append(str(arg))
        except Exception:
            pass

        log_entry = ConsoleLogEntry(
            id=self._generate_id(),
            timestamp_ms=timestamp_ms,
            video_frame=video_frame,
            level=level,
            message=msg.text,
            args=args,
            source=source,
            line_number=line_number,
            stack_trace=None,  # Console messages don't have stack traces
            url=self._page.url if self._page else "",
        )

        self.logs.append(log_entry)

        # Trigger error callback for screenshots
        if level == ConsoleLevel.ERROR and self._on_error_callback:
            self._invoke_callback(log_entry)

    async def _handle_page_error(self, error: Exception) -> None:
        """Handle uncaught page errors."""
        timestamp_ms = self.get_elapsed_ms()
        video_frame = self.get_video_frame()

        # Extract stack trace if available
        stack_trace = None
        if hasattr(error, "__traceback__"):
            import traceback
            stack_trace = "".join(traceback.format_exception(type(error), error, error.__traceback__))
        elif hasattr(error, "stack"):
            stack_trace = str(error.stack)
        else:
            stack_trace = str(error)

        log_entry = ConsoleLogEntry(
            id=self._generate_id(),
            timestamp_ms=timestamp_ms,
            video_frame=video_frame,
            level=ConsoleLevel.ERROR,
            message=f"Uncaught Error: {str(error)}",
            args=[],
            source="page",
            line_number=None,
            stack_trace=stack_trace,
            url=self._page.url if self._page else "",
        )

        self.logs.append(log_entry)

        # Trigger error callback for screenshots
        if self._on_error_callback:
            self._invoke_callback(log_entry)

    def get_logs(self) -> list[ConsoleLogEntry]:
        """Get all captured logs."""
        return self.logs

    def get_errors(self) -> list[ConsoleLogEntry]:
        """Get only error logs."""
        return [log for log in self.logs if log.level == ConsoleLevel.ERROR]

    def get_warnings(self) -> list[ConsoleLogEntry]:
        """Get only warning logs."""
        return [log for log in self.logs if log.level == ConsoleLevel.WARN]

    def get_summary(self) -> dict[str, int]:
        """Get log count summary."""
        summary = {
            "console_logs": len(self.logs),
            "console_warnings": 0,
            "console_errors": 0,
        }

        for log in self.logs:
            if log.level == ConsoleLevel.WARN:
                summary["console_warnings"] += 1
            elif log.level == ConsoleLevel.ERROR:
                summary["console_errors"] += 1

        return summary

    def to_json_data(self) -> dict:
        """Convert logs to JSON-serializable format."""
        return {
            "logs": [log.model_dump() for log in self.logs],
            "summary": self.get_summary(),
        }

    def clear(self) -> None:
        """Clear all captured logs."""
        self.logs = []
        self._log_count = 0
