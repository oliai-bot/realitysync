"""
Network request capture for RealitySync Debugger.

Captures all HTTP requests and responses including headers,
bodies, timing, and errors.
"""

from typing import Callable, Optional
from datetime import datetime

from playwright.async_api import Page, Request, Response, Route

from ..schemas.models import NetworkRequest, NetworkResponse


class NetworkCapture:
    """
    Captures HTTP network traffic with detailed timing.

    Includes request/response headers, bodies (with size limits),
    and error information for failed requests.
    """

    # Maximum body size to capture (to avoid memory issues)
    MAX_BODY_SIZE = 100 * 1024  # 100KB

    def __init__(
        self,
        get_elapsed_ms: Callable[[], float],
        get_video_frame: Callable[[], int],
    ):
        """
        Initialize network capture.

        Args:
            get_elapsed_ms: Function to get elapsed time in ms
            get_video_frame: Function to get current video frame number
        """
        self.get_elapsed_ms = get_elapsed_ms
        self.get_video_frame = get_video_frame
        self.requests: list[NetworkRequest] = []
        self.responses: list[NetworkResponse] = []
        self._request_times: dict[str, float] = {}  # Request ID -> start time
        self._request_count = 0
        self._page: Optional[Page] = None

    def _generate_id(self) -> str:
        """Generate unique request ID."""
        self._request_count += 1
        return f"req_{self._request_count:04d}"

    def _get_resource_type(self, request: Request) -> str:
        """Get resource type from request."""
        return request.resource_type or "other"

    async def attach(self, page: Page) -> None:
        """
        Attach network listeners to page.

        Args:
            page: Playwright page instance
        """
        self._page = page
        page.on("request", self._handle_request)
        page.on("response", self._handle_response)
        page.on("requestfailed", self._handle_request_failed)

    async def _handle_request(self, request: Request) -> None:
        """Handle outgoing request."""
        timestamp_ms = self.get_elapsed_ms()
        video_frame = self.get_video_frame()
        request_id = self._generate_id()

        # Store request start time for duration calculation
        self._request_times[request.url + str(timestamp_ms)] = timestamp_ms

        # Get headers (filter sensitive ones)
        headers = {}
        try:
            all_headers = await request.all_headers()
            for key, value in all_headers.items():
                # Mask sensitive headers
                if key.lower() in ("authorization", "cookie", "x-api-key"):
                    headers[key] = "***MASKED***"
                else:
                    headers[key] = value
        except Exception:
            pass

        # Get post data
        post_data = None
        try:
            post_data = request.post_data
            if post_data and len(post_data) > self.MAX_BODY_SIZE:
                post_data = post_data[:self.MAX_BODY_SIZE] + "... (truncated)"
        except Exception:
            pass

        network_request = NetworkRequest(
            id=request_id,
            timestamp_ms=timestamp_ms,
            video_frame=video_frame,
            method=request.method,
            url=request.url,
            headers=headers,
            post_data=post_data,
            resource_type=self._get_resource_type(request),
        )

        self.requests.append(network_request)

        # Store ID mapping for response matching
        request._realitysync_id = request_id  # type: ignore

    async def _handle_response(self, response: Response) -> None:
        """Handle incoming response."""
        timestamp_ms = self.get_elapsed_ms()
        video_frame = self.get_video_frame()

        # Get matching request ID
        request = response.request
        request_id = getattr(request, "_realitysync_id", "unknown")

        # Calculate duration
        start_time = self._request_times.get(request.url + str(timestamp_ms), timestamp_ms)
        duration_ms = timestamp_ms - start_time

        # Get headers
        headers = {}
        try:
            all_headers = await response.all_headers()
            for key, value in all_headers.items():
                headers[key] = value
        except Exception:
            pass

        # Get body (with size limit)
        body = None
        body_size = 0
        try:
            content_type = headers.get("content-type", "")
            # Only capture text-based responses
            if any(t in content_type for t in ["json", "text", "xml", "javascript"]):
                body_bytes = await response.body()
                body_size = len(body_bytes)
                if body_size <= self.MAX_BODY_SIZE:
                    body = body_bytes.decode("utf-8", errors="replace")
                else:
                    body = body_bytes[:self.MAX_BODY_SIZE].decode("utf-8", errors="replace") + "... (truncated)"
        except Exception:
            pass

        # Check for error status
        is_error = response.status >= 400

        network_response = NetworkResponse(
            request_id=request_id,
            timestamp_ms=timestamp_ms,
            video_frame=video_frame,
            status=response.status,
            status_text=response.status_text,
            headers=headers,
            body=body,
            body_size=body_size,
            duration_ms=duration_ms,
            is_error=is_error,
            error_text=None,
        )

        self.responses.append(network_response)

    async def _handle_request_failed(self, request: Request) -> None:
        """Handle failed request."""
        timestamp_ms = self.get_elapsed_ms()
        video_frame = self.get_video_frame()

        request_id = getattr(request, "_realitysync_id", "unknown")

        # Get failure reason
        failure = request.failure
        error_text = failure if failure else "Unknown error"

        network_response = NetworkResponse(
            request_id=request_id,
            timestamp_ms=timestamp_ms,
            video_frame=video_frame,
            status=0,
            status_text="Failed",
            headers={},
            body=None,
            body_size=0,
            duration_ms=0,
            is_error=True,
            error_text=str(error_text),
        )

        self.responses.append(network_response)

    def get_requests(self) -> list[NetworkRequest]:
        """Get all captured requests."""
        return self.requests

    def get_responses(self) -> list[NetworkResponse]:
        """Get all captured responses."""
        return self.responses

    def get_failed_requests(self) -> list[tuple[NetworkRequest, NetworkResponse]]:
        """Get request/response pairs for failed requests."""
        failed = []
        request_map = {r.id: r for r in self.requests}

        for response in self.responses:
            if response.is_error and response.request_id in request_map:
                failed.append((request_map[response.request_id], response))

        return failed

    def get_summary(self) -> dict[str, int]:
        """Get network summary."""
        failed_count = sum(1 for r in self.responses if r.is_error)
        return {
            "network_requests": len(self.requests),
            "failed_requests": failed_count,
        }

    def to_json_data(self) -> dict:
        """Convert to JSON-serializable format."""
        return {
            "requests": [req.model_dump() for req in self.requests],
            "responses": [resp.model_dump() for resp in self.responses],
            "summary": self.get_summary(),
        }

    def clear(self) -> None:
        """Clear all captured data."""
        self.requests = []
        self.responses = []
        self._request_times = {}
        self._request_count = 0
