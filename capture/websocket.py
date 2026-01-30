"""
WebSocket message capture for RealitySync Debugger.

Captures all WebSocket connections and their messages
for debugging real-time communication issues.
"""

import json
from typing import Callable, Optional, Any

from playwright.async_api import Page, WebSocket

from ..schemas.models import WebSocketMessage, WebSocketConnection


class WebSocketCapture:
    """
    Captures WebSocket connections and messages.

    Tracks connection lifecycle and all sent/received messages
    with timestamps for debugging real-time features.
    """

    def __init__(
        self,
        get_elapsed_ms: Callable[[], float],
        get_video_frame: Callable[[], int],
    ):
        """
        Initialize WebSocket capture.

        Args:
            get_elapsed_ms: Function to get elapsed time in ms
            get_video_frame: Function to get current video frame number
        """
        self.get_elapsed_ms = get_elapsed_ms
        self.get_video_frame = get_video_frame
        self.connections: list[WebSocketConnection] = []
        self._active_connections: dict[str, WebSocketConnection] = {}
        self._connection_count = 0
        self._message_count = 0
        self._page: Optional[Page] = None

    def _generate_connection_id(self) -> str:
        """Generate unique connection ID."""
        self._connection_count += 1
        return f"ws_{self._connection_count:03d}"

    def _generate_message_id(self) -> str:
        """Generate unique message ID."""
        self._message_count += 1
        return f"msg_{self._message_count:04d}"

    def _parse_message_data(self, data: str | bytes) -> Any:
        """
        Parse message data, attempting JSON decode.

        Args:
            data: Raw message data

        Returns:
            Parsed data (dict if JSON, string otherwise)
        """
        if isinstance(data, bytes):
            try:
                data = data.decode("utf-8")
            except UnicodeDecodeError:
                return f"<binary data: {len(data)} bytes>"

        # Try to parse as JSON
        try:
            return json.loads(data)
        except (json.JSONDecodeError, TypeError):
            return data

    async def attach(self, page: Page) -> None:
        """
        Attach WebSocket listener to page.

        Args:
            page: Playwright page instance
        """
        self._page = page
        page.on("websocket", self._handle_websocket)

    def _handle_websocket(self, ws: WebSocket) -> None:
        """Handle new WebSocket connection."""
        timestamp_ms = self.get_elapsed_ms()
        connection_id = self._generate_connection_id()

        connection = WebSocketConnection(
            id=connection_id,
            url=ws.url,
            connected_at_ms=timestamp_ms,
            closed_at_ms=None,
            close_reason=None,
            messages=[],
        )

        self._active_connections[ws.url] = connection
        self.connections.append(connection)

        # Attach message handlers
        ws.on("framesent", lambda payload: self._handle_frame_sent(ws.url, payload))
        ws.on("framereceived", lambda payload: self._handle_frame_received(ws.url, payload))
        ws.on("close", lambda: self._handle_close(ws.url))

    def _handle_frame_sent(self, ws_url: str, payload: str | bytes) -> None:
        """Handle outgoing WebSocket frame."""
        if ws_url not in self._active_connections:
            return

        connection = self._active_connections[ws_url]
        timestamp_ms = self.get_elapsed_ms()
        video_frame = self.get_video_frame()

        message = WebSocketMessage(
            id=self._generate_message_id(),
            timestamp_ms=timestamp_ms,
            video_frame=video_frame,
            direction="send",
            data=self._parse_message_data(payload),
            opcode=1 if isinstance(payload, str) else 2,
        )

        connection.messages.append(message)

    def _handle_frame_received(self, ws_url: str, payload: str | bytes) -> None:
        """Handle incoming WebSocket frame."""
        if ws_url not in self._active_connections:
            return

        connection = self._active_connections[ws_url]
        timestamp_ms = self.get_elapsed_ms()
        video_frame = self.get_video_frame()

        message = WebSocketMessage(
            id=self._generate_message_id(),
            timestamp_ms=timestamp_ms,
            video_frame=video_frame,
            direction="receive",
            data=self._parse_message_data(payload),
            opcode=1 if isinstance(payload, str) else 2,
        )

        connection.messages.append(message)

    def _handle_close(self, ws_url: str) -> None:
        """Handle WebSocket connection close."""
        if ws_url not in self._active_connections:
            return

        connection = self._active_connections[ws_url]
        connection.closed_at_ms = self.get_elapsed_ms()
        del self._active_connections[ws_url]

    def get_connections(self) -> list[WebSocketConnection]:
        """Get all WebSocket connections."""
        return self.connections

    def get_active_connections(self) -> list[WebSocketConnection]:
        """Get currently active connections."""
        return list(self._active_connections.values())

    def get_all_messages(self) -> list[tuple[str, WebSocketMessage]]:
        """Get all messages across all connections with connection URL."""
        messages = []
        for conn in self.connections:
            for msg in conn.messages:
                messages.append((conn.url, msg))
        return sorted(messages, key=lambda x: x[1].timestamp_ms)

    def get_summary(self) -> dict[str, int]:
        """Get WebSocket summary."""
        total_messages = sum(len(conn.messages) for conn in self.connections)
        return {
            "websocket_connections": len(self.connections),
            "websocket_messages": total_messages,
        }

    def to_json_data(self) -> dict:
        """Convert to JSON-serializable format."""
        return {
            "connections": [conn.model_dump() for conn in self.connections],
            "summary": self.get_summary(),
        }

    def clear(self) -> None:
        """Clear all captured data."""
        self.connections = []
        self._active_connections = {}
        self._connection_count = 0
        self._message_count = 0
