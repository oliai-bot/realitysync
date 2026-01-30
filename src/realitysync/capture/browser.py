"""
Playwright browser management for RealitySync Debugger.

Handles browser lifecycle, video recording, and tracing.
"""

import asyncio
from pathlib import Path
from typing import Optional, Callable, Any
from datetime import datetime

from playwright.async_api import (
    async_playwright,
    Browser,
    BrowserContext,
    Page,
    Playwright,
)

from ..config import DebugConfig


class BrowserManager:
    """
    Manages Playwright browser instance with video recording and tracing.

    This is the core component that provides the browser context
    for all other capture modules.
    """

    def __init__(self, config: DebugConfig, session_dir: Path):
        self.config = config
        self.session_dir = session_dir
        self.playwright: Optional[Playwright] = None
        self.browser: Optional[Browser] = None
        self.context: Optional[BrowserContext] = None
        self.page: Optional[Page] = None
        self.start_time: Optional[float] = None
        self._is_running = False

    @property
    def is_running(self) -> bool:
        """Check if browser session is active."""
        return self._is_running

    def get_elapsed_ms(self) -> float:
        """Get milliseconds elapsed since session start."""
        if self.start_time is None:
            return 0.0
        return (asyncio.get_event_loop().time() - self.start_time) * 1000

    def get_video_frame(self) -> int:
        """Calculate current video frame number based on elapsed time."""
        elapsed_ms = self.get_elapsed_ms()
        fps = self.config.video.fps
        return int((elapsed_ms / 1000) * fps)

    async def start(self) -> Page:
        """
        Start browser with video recording and tracing enabled.

        Returns:
            Page: The main page instance for interaction.
        """
        # Create required directories
        video_dir = self.session_dir / "video"
        video_dir.mkdir(parents=True, exist_ok=True)
        screenshots_dir = self.session_dir / "screenshots"
        screenshots_dir.mkdir(parents=True, exist_ok=True)

        # Initialize Playwright
        self.playwright = await async_playwright().start()

        # Select browser type
        browser_types = {
            "chromium": self.playwright.chromium,
            "firefox": self.playwright.firefox,
            "webkit": self.playwright.webkit,
        }
        browser_type = browser_types.get(
            self.config.browser.browser_type,
            self.playwright.chromium
        )

        # Launch browser
        self.browser = await browser_type.launch(
            headless=self.config.browser.headless,
            slow_mo=self.config.browser.slow_mo,
            devtools=self.config.browser.devtools,
        )

        # Create context with video recording
        context_options = {
            "viewport": {
                "width": self.config.video.width,
                "height": self.config.video.height,
            },
            "locale": self.config.browser.locale,
            "timezone_id": self.config.browser.timezone,
            "record_video_dir": str(video_dir),
            "record_video_size": {
                "width": self.config.video.width,
                "height": self.config.video.height,
            },
        }

        self.context = await self.browser.new_context(**context_options)

        # Start tracing if enabled
        if self.config.capture.tracing:
            await self.context.tracing.start(
                screenshots=True,
                snapshots=True,
                sources=True,
            )

        # Create main page
        self.page = await self.context.new_page()

        # Record start time
        self.start_time = asyncio.get_event_loop().time()
        self._is_running = True

        return self.page

    async def navigate(self, url: str) -> None:
        """Navigate to the target URL."""
        if self.page is None:
            raise RuntimeError("Browser not started. Call start() first.")

        await self.page.goto(url, wait_until="networkidle")

    async def take_screenshot(self, name: str) -> Path:
        """
        Take a screenshot and save to screenshots directory.

        Args:
            name: Screenshot filename (without extension)

        Returns:
            Path to saved screenshot
        """
        if self.page is None:
            raise RuntimeError("Browser not started.")

        screenshot_path = self.session_dir / "screenshots" / f"{name}.png"
        await self.page.screenshot(path=str(screenshot_path), full_page=False)
        return screenshot_path

    async def stop(self) -> dict[str, Path]:
        """
        Stop browser and save all recordings.

        Returns:
            Dict with paths to saved files (video, trace)
        """
        saved_files = {}
        self._is_running = False

        try:
            if self.page:
                # Get video path before closing
                video = self.page.video
                if video:
                    await self.page.close()
                    video_path = await video.path()
                    # Rename to session.webm with retry logic
                    final_video_path = self.session_dir / "video" / "session.webm"
                    if video_path and Path(video_path).exists():
                        import time
                        for attempt in range(3):
                            try:
                                # Wait a bit for file to be released
                                await asyncio.sleep(0.5)
                                Path(video_path).rename(final_video_path)
                                saved_files["video"] = final_video_path
                                break
                            except (PermissionError, OSError) as e:
                                if attempt == 2:
                                    # Keep original filename
                                    saved_files["video"] = Path(video_path)
                                    print(f"[BrowserManager] Video saved as: {Path(video_path).name}")
                else:
                    await self.page.close()

            # Save trace if enabled
            if self.context and self.config.capture.tracing:
                try:
                    trace_path = self.session_dir / "trace.zip"
                    await self.context.tracing.stop(path=str(trace_path))
                    saved_files["trace"] = trace_path
                except Exception as e:
                    print(f"[BrowserManager] Trace save error: {e}")

            # Close context and browser with proper cleanup
            if self.context:
                try:
                    await self.context.close()
                except Exception:
                    pass  # Suppress errors if already closed

            if self.browser:
                try:
                    await self.browser.close()
                except Exception:
                    pass  # Suppress errors if already closed

            if self.playwright:
                try:
                    await self.playwright.stop()
                except Exception:
                    pass  # Suppress errors during playwright cleanup

        except Exception as e:
            print(f"[BrowserManager] Error during shutdown: {e}")

        return saved_files

    async def inject_event_listeners(self, callback: Callable[[str, Any], None]) -> None:
        """
        Inject JavaScript event listeners for capturing user interactions.

        Args:
            callback: Function to call with event type and data
        """
        if self.page is None:
            raise RuntimeError("Browser not started.")

        # Expose Python function to browser
        await self.page.expose_function("__realitySyncCallback", callback)

        # Inject event capturing script (IIFE - Immediately Invoked Function Expression)
        await self.page.add_init_script("""
            (() => {
                // Helper to get element info
                function getElementInfo(element) {
                    if (!element) return null;

                    const rect = element.getBoundingClientRect();
                    const computedSelector = getSelector(element);

                    return {
                        selector: computedSelector,
                        tag: element.tagName,
                        text: (element.innerText || element.textContent || '').slice(0, 100),
                        id: element.id || null,
                        classList: Array.from(element.classList),
                        attributes: {
                            type: element.getAttribute('type'),
                            name: element.getAttribute('name'),
                            placeholder: element.getAttribute('placeholder'),
                            href: element.getAttribute('href'),
                            'data-testid': element.getAttribute('data-testid'),
                        },
                        boundingBox: {
                            x: rect.x,
                            y: rect.y,
                            width: rect.width,
                            height: rect.height
                        }
                    };
                }

                // Generate unique CSS selector for element
                function getSelector(element) {
                    if (element.id) {
                        return '#' + element.id;
                    }

                    if (element.getAttribute('data-testid')) {
                        return `[data-testid="${element.getAttribute('data-testid')}"]`;
                    }

                    const path = [];
                    while (element && element.nodeType === Node.ELEMENT_NODE) {
                        let selector = element.tagName.toLowerCase();

                        if (element.className && typeof element.className === 'string') {
                            const classes = element.className.trim().split(/\\s+/).slice(0, 2);
                            if (classes.length > 0 && classes[0]) {
                                selector += '.' + classes.join('.');
                            }
                        }

                        path.unshift(selector);
                        if (path.length >= 3) break;
                        element = element.parentElement;
                    }

                    return path.join(' > ');
                }

                // Get active modifiers
                function getModifiers(event) {
                    const mods = [];
                    if (event.ctrlKey) mods.push('ctrl');
                    if (event.shiftKey) mods.push('shift');
                    if (event.altKey) mods.push('alt');
                    if (event.metaKey) mods.push('meta');
                    return mods;
                }

                // Click events
                document.addEventListener('click', (e) => {
                    window.__realitySyncCallback('click', {
                        x: e.clientX,
                        y: e.clientY,
                        button: ['left', 'middle', 'right'][e.button] || 'left',
                        target: getElementInfo(e.target),
                        modifiers: getModifiers(e),
                        timestamp: Date.now()
                    });
                }, true);

                // Double click events
                document.addEventListener('dblclick', (e) => {
                    window.__realitySyncCallback('dblclick', {
                        x: e.clientX,
                        y: e.clientY,
                        target: getElementInfo(e.target),
                        modifiers: getModifiers(e),
                        timestamp: Date.now()
                    });
                }, true);

                // Keyboard events
                document.addEventListener('keydown', (e) => {
                    const isPasswordField = e.target.type === 'password';
                    window.__realitySyncCallback('keyboard', {
                        key: isPasswordField ? '***' : e.key,
                        code: e.code,
                        action: 'down',
                        modifiers: getModifiers(e),
                        target: getElementInfo(e.target),
                        isPasswordField: isPasswordField,
                        timestamp: Date.now()
                    });
                }, true);

                // Scroll events (throttled)
                let scrollTimeout = null;
                document.addEventListener('scroll', (e) => {
                    if (scrollTimeout) return;
                    scrollTimeout = setTimeout(() => {
                        scrollTimeout = null;
                        window.__realitySyncCallback('scroll', {
                            x: window.scrollX,
                            y: window.scrollY,
                            target: getElementInfo(e.target === document ? document.body : e.target),
                            timestamp: Date.now()
                        });
                    }, 100);
                }, true);

                // Input events (for form tracking)
                document.addEventListener('input', (e) => {
                    const isPasswordField = e.target.type === 'password';
                    window.__realitySyncCallback('input', {
                        value: isPasswordField ? '***' : (e.target.value || '').slice(0, 50),
                        target: getElementInfo(e.target),
                        isPasswordField: isPasswordField,
                        timestamp: Date.now()
                    });
                }, true);

                console.log('[RealitySync] Event listeners injected');
            })()
        """)

    async def wait_for_user_stop(self, on_stop: Optional[Callable] = None) -> None:
        """
        Wait for user to press ESC or Ctrl+C to stop the session.

        Also monitors for duration limit and browser closure.
        """
        if self.page is None:
            raise RuntimeError("Browser not started.")

        stop_event = asyncio.Event()
        browser_closed_event = asyncio.Event()

        # Async function to handle ESC key press
        async def handle_esc_press():
            """Handle ESC key press from browser."""
            print("\n[RealitySync] ESC key detected - stopping session...")
            stop_event.set()

        # Set up ESC key handler via page
        await self.page.expose_function("__realitySyncStop", handle_esc_press)
        await self.page.evaluate("""
            document.addEventListener('keydown', (e) => {
                if (e.key === 'Escape') {
                    console.log('[RealitySync] ESC pressed');
                    window.__realitySyncStop();
                }
            }, { capture: true });
            console.log('[RealitySync] ESC handler registered');
        """)

        # Set up browser close handler
        if self.context:
            self.context.on("close", lambda: browser_closed_event.set())

        # Wait for any stop condition
        tasks = [
            asyncio.create_task(stop_event.wait()),
            asyncio.create_task(browser_closed_event.wait()),
        ]

        try:
            # Wait for first completion (ESC, browser close, or timeout)
            done, pending = await asyncio.wait(
                tasks,
                timeout=self.config.duration_seconds,
                return_when=asyncio.FIRST_COMPLETED
            )

            # Cancel remaining tasks
            for task in pending:
                task.cancel()

            # Check what triggered the stop
            if browser_closed_event.is_set():
                print("\n[RealitySync] Browser closed by user")
            elif not stop_event.is_set():
                print(f"\n[RealitySync] Duration limit reached ({self.config.duration_seconds}s)")

        except asyncio.TimeoutError:
            print(f"\n[RealitySync] Duration limit reached ({self.config.duration_seconds}s)")

        if on_stop:
            on_stop()
