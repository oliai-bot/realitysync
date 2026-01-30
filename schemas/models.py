"""
Pydantic data models for RealitySync Debugger.

These models define the structure of all captured data,
ensuring type safety and enabling AI-friendly JSON serialization.
"""

from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any, Optional, Union
from pydantic import BaseModel, Field


class EventType(str, Enum):
    """Types of user input events."""
    CLICK = "click"
    DBLCLICK = "dblclick"
    KEYBOARD = "keyboard"
    SCROLL = "scroll"
    HOVER = "hover"
    DRAG = "drag"
    INPUT = "input"


class ConsoleLevel(str, Enum):
    """Browser console log levels."""
    LOG = "log"
    INFO = "info"
    WARN = "warn"
    ERROR = "error"
    DEBUG = "debug"


class ElementTarget(BaseModel):
    """Information about a DOM element that was interacted with."""

    selector: str = Field(description="CSS selector for the element")
    tag: str = Field(description="HTML tag name (e.g., BUTTON, DIV)")
    text: Optional[str] = Field(default=None, description="Text content of the element")
    id: Optional[str] = Field(default=None, description="Element ID if present")
    class_list: list[str] = Field(default_factory=list, description="CSS classes")
    attributes: dict[str, str] = Field(default_factory=dict, description="Key attributes")
    bounding_box: Optional[dict[str, float]] = Field(
        default=None,
        description="Element position and size {x, y, width, height}"
    )


class UserInputEvent(BaseModel):
    """Base class for all user input events."""

    id: str = Field(description="Unique event ID")
    type: EventType = Field(description="Event type")
    timestamp_ms: float = Field(description="Milliseconds since session start")
    video_frame: Optional[int] = Field(default=None, description="Corresponding video frame number")


class ClickEvent(UserInputEvent):
    """Mouse click event with position and target element."""

    type: EventType = EventType.CLICK
    x: int = Field(description="X coordinate in viewport")
    y: int = Field(description="Y coordinate in viewport")
    button: str = Field(default="left", description="Mouse button (left, right, middle)")
    target: Optional[ElementTarget] = Field(default=None, description="Clicked element info")
    modifiers: list[str] = Field(default_factory=list, description="Modifier keys held (ctrl, shift, etc)")


class KeyboardEvent(UserInputEvent):
    """Keyboard input event."""

    type: EventType = EventType.KEYBOARD
    key: str = Field(description="Key pressed")
    code: str = Field(description="Physical key code")
    action: str = Field(default="press", description="press, down, or up")
    modifiers: list[str] = Field(default_factory=list, description="Modifier keys")
    target: Optional[ElementTarget] = Field(default=None, description="Focused element")
    # Sensitive data like passwords should be masked
    is_password_field: bool = Field(default=False, description="If typing in password field")


class ScrollEvent(UserInputEvent):
    """Scroll event."""

    type: EventType = EventType.SCROLL
    x: int = Field(description="X scroll position")
    y: int = Field(description="Y scroll position")
    delta_x: float = Field(default=0, description="Horizontal scroll amount")
    delta_y: float = Field(default=0, description="Vertical scroll amount")
    target: Optional[ElementTarget] = Field(default=None, description="Scrolled element")


class ConsoleLogEntry(BaseModel):
    """Browser console log entry."""

    id: str = Field(description="Unique log ID")
    timestamp_ms: float = Field(description="Milliseconds since session start")
    video_frame: Optional[int] = Field(default=None, description="Corresponding video frame")
    level: ConsoleLevel = Field(description="Log level")
    message: str = Field(description="Log message")
    args: list[Any] = Field(default_factory=list, description="Additional arguments")
    source: Optional[str] = Field(default=None, description="Source file")
    line_number: Optional[int] = Field(default=None, description="Line number in source")
    stack_trace: Optional[str] = Field(default=None, description="Stack trace for errors")
    url: str = Field(default="", description="Page URL when log occurred")


class NetworkRequest(BaseModel):
    """HTTP request information."""

    id: str = Field(description="Unique request ID")
    timestamp_ms: float = Field(description="Request start time")
    video_frame: Optional[int] = Field(default=None, description="Corresponding video frame")
    method: str = Field(description="HTTP method")
    url: str = Field(description="Request URL")
    headers: dict[str, str] = Field(default_factory=dict, description="Request headers")
    post_data: Optional[str] = Field(default=None, description="Request body")
    resource_type: str = Field(default="other", description="Resource type (xhr, fetch, document, etc)")


class NetworkResponse(BaseModel):
    """HTTP response information."""

    request_id: str = Field(description="Matching request ID")
    timestamp_ms: float = Field(description="Response received time")
    video_frame: Optional[int] = Field(default=None, description="Corresponding video frame")
    status: int = Field(description="HTTP status code")
    status_text: str = Field(description="Status text")
    headers: dict[str, str] = Field(default_factory=dict, description="Response headers")
    body: Optional[str] = Field(default=None, description="Response body (truncated if large)")
    body_size: int = Field(default=0, description="Response body size in bytes")
    duration_ms: float = Field(default=0, description="Request duration")
    is_error: bool = Field(default=False, description="If request failed")
    error_text: Optional[str] = Field(default=None, description="Error message if failed")


class WebSocketMessage(BaseModel):
    """Single WebSocket message."""

    id: str = Field(description="Unique message ID")
    timestamp_ms: float = Field(description="Message timestamp")
    video_frame: Optional[int] = Field(default=None, description="Corresponding video frame")
    direction: str = Field(description="send or receive")
    data: Any = Field(description="Message payload")
    opcode: int = Field(default=1, description="WebSocket opcode (1=text, 2=binary)")


class WebSocketConnection(BaseModel):
    """WebSocket connection and its messages."""

    id: str = Field(description="Connection ID")
    url: str = Field(description="WebSocket URL")
    connected_at_ms: float = Field(description="Connection timestamp")
    closed_at_ms: Optional[float] = Field(default=None, description="Close timestamp")
    close_reason: Optional[str] = Field(default=None, description="Close reason")
    messages: list[WebSocketMessage] = Field(default_factory=list, description="All messages")


class SessionSummary(BaseModel):
    """Summary statistics for a debug session."""

    total_duration_ms: float = Field(description="Total session duration")
    total_clicks: int = Field(default=0, description="Number of clicks")
    total_keystrokes: int = Field(default=0, description="Number of key presses")
    total_scrolls: int = Field(default=0, description="Number of scroll events")
    console_logs: int = Field(default=0, description="Total console logs")
    console_warnings: int = Field(default=0, description="Console warnings")
    console_errors: int = Field(default=0, description="Console errors")
    network_requests: int = Field(default=0, description="Total HTTP requests")
    failed_requests: int = Field(default=0, description="Failed HTTP requests")
    websocket_connections: int = Field(default=0, description="WebSocket connections")
    websocket_messages: int = Field(default=0, description="Total WS messages")


class SessionManifest(BaseModel):
    """
    Main manifest file for AI analysis.

    This is the first file Claude Code should read to understand the session.
    """

    session_id: str = Field(description="Unique session identifier")
    created_at: datetime = Field(description="Session creation timestamp")
    target_url: str = Field(description="Debugged URL")
    browser: str = Field(description="Browser used (chromium, firefox, webkit)")
    viewport: dict[str, int] = Field(description="Browser viewport size")

    # File paths relative to session directory
    files: dict[str, str] = Field(description="Map of data type to file path")

    # Summary for quick overview
    summary: SessionSummary = Field(description="Session statistics")

    # Instructions for Claude Code
    ai_instructions: str = Field(
        default="""이 폴더는 사용자가 웹서비스를 실제로 사용하며 발생한 버그를 캡처한 디버깅 세션입니다.

분석 순서:
1. 이 manifest.json으로 전체 개요를 파악하세요.
2. console.json에서 에러(level: "error")를 먼저 확인하세요.
3. events.json에서 사용자의 클릭 시점과 console 에러 시점을 비교하세요.
4. network.json에서 실패한 요청(is_error: true)을 확인하세요.
5. websocket.json에서 비정상적인 메시지 패턴을 찾으세요.
6. video 파일로 시각적 버그(깜빡임, 프리징)를 확인하세요.

타임스탬프 동기화:
- 모든 timestamp_ms는 세션 시작 시점(0ms)부터의 경과 시간입니다.
- video_frame은 해당 이벤트가 발생한 비디오 프레임 번호입니다.
- FPS 30 기준: frame 30 = 1초 시점

버그 분석 시 확인할 사항:
- 클릭 후 UI 반응이 없거나 늦은 경우 → 이벤트 핸들러 문제
- 콘솔 에러와 사용자 액션의 상관관계 → 예외 처리 누락
- 네트워크 요청 실패 → API 엔드포인트 또는 CORS 문제
- WebSocket 메시지 누락 → 연결 끊김 또는 핸들러 문제
""",
        description="Instructions for AI analysis"
    )


class TimelineEntry(BaseModel):
    """
    Single entry in the unified timeline.

    Allows correlating events across different data types.
    """

    timestamp_ms: float = Field(description="Event timestamp")
    video_frame: int = Field(description="Video frame number")
    source: str = Field(description="Data source (event, console, network, websocket)")
    event_type: str = Field(description="Specific event type")
    event_id: str = Field(description="Reference to original event")
    summary: str = Field(description="Human-readable summary")
    severity: str = Field(default="info", description="info, warning, error")


class DebugSession(BaseModel):
    """
    Complete debug session data.

    This is an in-memory representation during capture.
    Saved to separate JSON files after session ends.
    """

    manifest: SessionManifest
    events: list[Union[ClickEvent, KeyboardEvent, ScrollEvent]] = Field(default_factory=list)
    console_logs: list[ConsoleLogEntry] = Field(default_factory=list)
    network_requests: list[NetworkRequest] = Field(default_factory=list)
    network_responses: list[NetworkResponse] = Field(default_factory=list)
    websocket_connections: list[WebSocketConnection] = Field(default_factory=list)
    timeline: list[TimelineEntry] = Field(default_factory=list)
