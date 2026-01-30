"""
Configuration module for RealitySync Debugger.

Defines all configurable settings using Pydantic for validation.
"""

from pathlib import Path
from typing import Optional, Literal
from pydantic import BaseModel, Field, field_validator
import os


class VideoConfig(BaseModel):
    """Video recording configuration."""

    width: int = Field(default=1920, ge=640, le=3840, description="Video width in pixels")
    height: int = Field(default=1080, ge=480, le=2160, description="Video height in pixels")
    fps: int = Field(default=30, ge=15, le=60, description="Frames per second")
    format: Literal["webm", "mp4"] = Field(default="webm", description="Video format")


class CaptureConfig(BaseModel):
    """Capture settings for different data types."""

    video: bool = Field(default=True, description="Enable screen recording")
    console: bool = Field(default=True, description="Capture browser console logs")
    network: bool = Field(default=True, description="Capture HTTP requests/responses")
    websocket: bool = Field(default=True, description="Capture WebSocket messages")
    user_input: bool = Field(default=True, description="Capture clicks, keyboard, scroll")
    screenshots_on_error: bool = Field(default=True, description="Take screenshot on console errors")
    tracing: bool = Field(default=True, description="Enable Playwright tracing")


class StorageConfig(BaseModel):
    """Storage and cleanup configuration."""

    max_sessions: int = Field(default=10, ge=1, le=100, description="Maximum sessions to keep")
    max_age_days: int = Field(default=7, ge=1, le=90, description="Max age in days before auto-cleanup")
    compress_old_sessions: bool = Field(default=True, description="Compress sessions older than 1 day")


class BrowserConfig(BaseModel):
    """Playwright browser configuration."""

    browser_type: Literal["chromium", "firefox", "webkit"] = Field(
        default="chromium",
        description="Browser engine to use"
    )
    headless: bool = Field(default=False, description="Run browser in headless mode")
    slow_mo: int = Field(default=0, ge=0, le=1000, description="Slow down operations by ms")
    devtools: bool = Field(default=False, description="Open DevTools automatically")
    locale: str = Field(default="ko-KR", description="Browser locale")
    timezone: str = Field(default="Asia/Seoul", description="Browser timezone")


class DebugConfig(BaseModel):
    """Main configuration for RealitySync Debugger."""

    # Session settings
    session_dir: Path = Field(
        default_factory=lambda: Path.cwd() / ".debug_sessions",
        description="Directory to store debug sessions"
    )
    duration_seconds: int = Field(
        default=300,
        ge=10,
        le=3600,
        description="Maximum recording duration in seconds"
    )

    # Sub-configurations
    video: VideoConfig = Field(default_factory=VideoConfig)
    capture: CaptureConfig = Field(default_factory=CaptureConfig)
    storage: StorageConfig = Field(default_factory=StorageConfig)
    browser: BrowserConfig = Field(default_factory=BrowserConfig)

    # Target URL
    target_url: str = Field(
        default="http://localhost:5173",
        description="URL to debug"
    )

    @field_validator("session_dir", mode="before")
    @classmethod
    def ensure_path(cls, v):
        """Convert string to Path if needed."""
        if isinstance(v, str):
            return Path(v)
        return v

    @field_validator("target_url", mode="before")
    @classmethod
    def validate_url(cls, v):
        """Ensure URL has protocol."""
        if v and not v.startswith(("http://", "https://")):
            return f"http://{v}"
        return v

    def get_session_path(self, session_id: str) -> Path:
        """Get path for a specific session."""
        return self.session_dir / session_id

    @classmethod
    def from_env(cls) -> "DebugConfig":
        """Create config from environment variables."""
        return cls(
            session_dir=Path(os.getenv("REALITYSYNC_SESSION_DIR", ".debug_sessions")),
            duration_seconds=int(os.getenv("REALITYSYNC_DURATION", "300")),
            target_url=os.getenv("REALITYSYNC_TARGET_URL", "http://localhost:5173"),
        )

    class Config:
        """Pydantic model configuration."""
        arbitrary_types_allowed = True
