import logging
import time
import uuid

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request

log = logging.getLogger("hr_agent.http")


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        rid = uuid.uuid4().hex[:12]
        request.state.request_id = rid
        start = time.perf_counter()
        log.info("request_start id=%s %s %s", rid, request.method, request.url.path)
        try:
            response = await call_next(request)
        except Exception:
            log.exception("request_error id=%s %s", rid, request.url.path)
            raise
        ms = (time.perf_counter() - start) * 1000
        log.info(
            "request_end id=%s %s %s status=%s ms=%.1f",
            rid,
            request.method,
            request.url.path,
            getattr(response, "status_code", "?"),
            ms,
        )
        response.headers["X-Request-ID"] = rid
        return response
