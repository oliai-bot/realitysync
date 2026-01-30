"""
RealitySync Debugger - Human-in-the-Loop Web Debugging Tool

A comprehensive debugging tool that captures real user interactions
with web applications for AI-assisted analysis by Claude Code.

Features:
- Screen recording with 30 FPS video
- User input logging (clicks, keyboard, scroll) with element selectors
- Browser console capture (log, warn, error with stack traces)
- Network request/response capture with timing
- WebSocket message capture
- AI-friendly output format with manifest.json

Usage:
    python -m realitysync capture http://localhost:5173 --duration 60
    python -m realitysync list
    python -m realitysync clean --older-than 7d
"""

__version__ = "1.0.0"
__author__ = "RealitySync Team"

from .debugger import RealitySyncDebugger
from .config import DebugConfig

__all__ = ["RealitySyncDebugger", "DebugConfig", "__version__"]
