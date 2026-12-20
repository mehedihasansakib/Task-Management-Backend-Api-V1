
import logging
import time

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

logger = logging.getLogger(__name__)

class RequestLoggingMiddleware(BaseHTTPMiddleware):

    async def dispatch(
        self,
        request: Request,
        call_next,
    ) -> Response:

        start_time = time.perf_counter()

        try:
            response = await call_next(request)

        except Exception:
            duration = time.perf_counter() - start_time

            logger.exception(
                "Request failed: method=%s path=%s duration=%.3fs",
                request.method,
                request.url.path,
                duration,
            )

            raise

        duration = time.perf_counter() - start_time

        logger.info(
            "Request completed: method=%s path=%s status=%s duration=%.3fs",
            request.method,
            request.url.path,
            response.status_code,
            duration,
        )

        return response