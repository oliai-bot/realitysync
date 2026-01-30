"""
Capture modules for RealitySync Debugger.

Each module handles capturing a specific type of data from the browser.
"""

from .browser import BrowserManager
from .events import EventCapture
from .console import ConsoleCapture
from .network import NetworkCapture
from .websocket import WebSocketCapture

__all__ = [
    "BrowserManager",
    "EventCapture",
    "ConsoleCapture",
    "NetworkCapture",
    "WebSocketCapture",
]
