"""
User input event capture for RealitySync Debugger.

Captures clicks, keyboard input, scrolls, and other user interactions
with element context for precise debugging.
"""

import uuid
from typing import Any, Callable, Optional
from datetime import datetime

from ..schemas.models import (
    EventType,
    ClickEvent,
    KeyboardEvent,
    ScrollEvent,
    ElementTarget,
    UserInputEvent,
)


class EventCapture:
    """
    Captures and processes user input events from the browser.

    Works with injected JavaScript event listeners to capture
    detailed interaction data including target element selectors.
    """

    def __init__(self, get_elapsed_ms: Callable[[], float], get_video_frame: Callable[[], int]):
        """
        Initialize event capture.

        Args:
            get_elapsed_ms: Function to get elapsed time in ms
            get_video_frame: Function to get current video frame number
        """
        self.get_elapsed_ms = get_elapsed_ms
        self.get_video_frame = get_video_frame
        self.events: list[UserInputEvent] = []
        self._event_count = 0
        self._on_event_callback: Optional[Callable[[UserInputEvent], None]] = None

    def set_callback(self, callback: Callable[[UserInputEvent], None]) -> None:
        """Set callback to be called when event is captured."""
        self._on_event_callback = callback

    def _generate_id(self, prefix: str = "evt") -> str:
        """Generate unique event ID."""
        self._event_count += 1
        return f"{prefix}_{self._event_count:04d}"

    def _parse_target(self, target_data: Optional[dict]) -> Optional[ElementTarget]:
        """Parse element target data from JavaScript."""
        if not target_data:
            return None

        return ElementTarget(
            selector=target_data.get("selector", ""),
            tag=target_data.get("tag", "UNKNOWN"),
            text=target_data.get("text"),
            id=target_data.get("id"),
            class_list=target_data.get("classList", []),
            attributes={k: v for k, v in target_data.get("attributes", {}).items() if v},
            bounding_box=target_data.get("boundingBox"),
        )

    def handle_event(self, event_type: str, data: dict[str, Any]) -> None:
        """
        Handle incoming event from browser.

        This is called by the JavaScript event listeners via Playwright's
        expose_function mechanism.

        Args:
            event_type: Type of event (click, keyboard, scroll, etc.)
            data: Event data from JavaScript
        """
        timestamp_ms = self.get_elapsed_ms()
        video_frame = self.get_video_frame()

        event: Optional[UserInputEvent] = None

        if event_type == "click":
            event = ClickEvent(
                id=self._generate_id("click"),
                type=EventType.CLICK,
                timestamp_ms=timestamp_ms,
                video_frame=video_frame,
                x=data.get("x", 0),
                y=data.get("y", 0),
                button=data.get("button", "left"),
                target=self._parse_target(data.get("target")),
                modifiers=data.get("modifiers", []),
            )

        elif event_type == "dblclick":
            event = ClickEvent(
                id=self._generate_id("dblclick"),
                type=EventType.DBLCLICK,
                timestamp_ms=timestamp_ms,
                video_frame=video_frame,
                x=data.get("x", 0),
                y=data.get("y", 0),
                button=data.get("button", "left"),
                target=self._parse_target(data.get("target")),
                modifiers=data.get("modifiers", []),
            )

        elif event_type == "keyboard":
            event = KeyboardEvent(
                id=self._generate_id("key"),
                type=EventType.KEYBOARD,
                timestamp_ms=timestamp_ms,
                video_frame=video_frame,
                key=data.get("key", ""),
                code=data.get("code", ""),
                action=data.get("action", "press"),
                modifiers=data.get("modifiers", []),
                target=self._parse_target(data.get("target")),
                is_password_field=data.get("isPasswordField", False),
            )

        elif event_type == "scroll":
            event = ScrollEvent(
                id=self._generate_id("scroll"),
                type=EventType.SCROLL,
                timestamp_ms=timestamp_ms,
                video_frame=video_frame,
                x=data.get("x", 0),
                y=data.get("y", 0),
                delta_x=data.get("deltaX", 0),
                delta_y=data.get("deltaY", 0),
                target=self._parse_target(data.get("target")),
            )

        elif event_type == "input":
            # Input events are logged but not stored as separate events
            # They're useful for understanding form interactions
            pass

        if event:
            self.events.append(event)
            if self._on_event_callback:
                self._on_event_callback(event)

    def get_events(self) -> list[UserInputEvent]:
        """Get all captured events."""
        return self.events

    def get_summary(self) -> dict[str, int]:
        """Get event count summary."""
        summary = {
            "total_clicks": 0,
            "total_keystrokes": 0,
            "total_scrolls": 0,
        }

        for event in self.events:
            if event.type in (EventType.CLICK, EventType.DBLCLICK):
                summary["total_clicks"] += 1
            elif event.type == EventType.KEYBOARD:
                summary["total_keystrokes"] += 1
            elif event.type == EventType.SCROLL:
                summary["total_scrolls"] += 1

        return summary

    def to_json_data(self) -> dict:
        """Convert events to JSON-serializable format."""
        return {
            "events": [event.model_dump() for event in self.events],
            "summary": self.get_summary(),
        }

    def clear(self) -> None:
        """Clear all captured events."""
        self.events = []
        self._event_count = 0
