from fastapi import Request
from fastapi.responses import JSONResponse


async def http_error_handler(request: Request, exc: Exception):  # noqa: ARG001
    # Catch-all for unexpected errors to avoid leaking internals in production.
    return JSONResponse(status_code=500, content={"detail": "Internal Server Error"})
 
