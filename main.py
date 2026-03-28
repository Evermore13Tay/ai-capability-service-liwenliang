import logging
from time import perf_counter
from uuid import uuid4

from fastapi import Depends, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from capability_service import CapabilityService
from config import get_settings
from errors import CapabilityError
from schemas import CapabilityRunError, CapabilityRunRequest, CapabilityRunSuccess, ErrorData, MetaData, SuccessData

settings = get_settings()

logging.basicConfig(
    level=settings.log_level.upper(),
    format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
    force=True,
)
logger = logging.getLogger("capability-service")

app = FastAPI(title=settings.app_name, version="0.1.0")


def get_capability_service() -> CapabilityService:
    return CapabilityService(get_settings())


def build_error_response(
    *,
    request_id: str,
    capability: str,
    elapsed_ms: int,
    code: str,
    message: str,
    details: dict | list,
    status_code: int,
) -> JSONResponse:
    payload = CapabilityRunError(
        error=ErrorData(
            code=code,
            message=message,
            details=details,
        ),
        meta=MetaData(
            request_id=request_id,
            capability=capability,
            elapsed_ms=elapsed_ms,
        ),
    )
    return JSONResponse(status_code=status_code, content=payload.model_dump())


@app.middleware("http")
async def request_context_middleware(request: Request, call_next):
    request.state.started_at = perf_counter()
    request.state.request_id = str(uuid4())
    request.state.capability = "unknown"
    response = await call_next(request)
    elapsed_ms = int((perf_counter() - request.state.started_at) * 1000)
    logger.info(
        "request_id=%s method=%s path=%s capability=%s status_code=%s elapsed_ms=%s",
        getattr(request.state, "request_id", "-"),
        request.method,
        request.url.path,
        getattr(request.state, "capability", "unknown"),
        response.status_code,
        elapsed_ms,
    )
    return response


@app.get("/healthz")
async def healthz() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/v1/capabilities/run", response_model=CapabilityRunSuccess | CapabilityRunError)
async def run_capability(
    payload: CapabilityRunRequest,
    request: Request,
    service: CapabilityService = Depends(get_capability_service),
) -> CapabilityRunSuccess:
    started_at = perf_counter()
    request_id = payload.request_id or str(uuid4())

    request.state.request_id = request_id
    request.state.capability = payload.capability

    result = await service.run(payload.capability, payload.input)
    elapsed_ms = int((perf_counter() - started_at) * 1000)
    request.state.elapsed_ms = elapsed_ms

    return CapabilityRunSuccess(
        data=SuccessData(result=result),
        meta=MetaData(
            request_id=request_id,
            capability=payload.capability,
            elapsed_ms=elapsed_ms,
        ),
    )


@app.exception_handler(CapabilityError)
async def capability_error_handler(request: Request, exc: CapabilityError) -> JSONResponse:
    elapsed_ms = int((perf_counter() - getattr(request.state, "started_at", perf_counter())) * 1000)
    return build_error_response(
        request_id=getattr(request.state, "request_id", str(uuid4())),
        capability=getattr(request.state, "capability", "unknown"),
        elapsed_ms=elapsed_ms,
        code=exc.code,
        message=exc.message,
        details=exc.details,
        status_code=exc.status_code,
    )


@app.exception_handler(RequestValidationError)
async def request_validation_error_handler(
    request: Request,
    exc: RequestValidationError,
) -> JSONResponse:
    elapsed_ms = int((perf_counter() - getattr(request.state, "started_at", perf_counter())) * 1000)
    return build_error_response(
        request_id=getattr(request.state, "request_id", str(uuid4())),
        capability=getattr(request.state, "capability", "unknown"),
        elapsed_ms=elapsed_ms,
        code="INVALID_REQUEST",
        message="Request body validation failed.",
        details=exc.errors(),
        status_code=422,
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    logger.exception("Unhandled exception while processing request: %s", exc)
    elapsed_ms = int((perf_counter() - getattr(request.state, "started_at", perf_counter())) * 1000)
    return build_error_response(
        request_id=getattr(request.state, "request_id", str(uuid4())),
        capability=getattr(request.state, "capability", "unknown"),
        elapsed_ms=elapsed_ms,
        code="INTERNAL_ERROR",
        message="An unexpected internal error occurred.",
        details={},
        status_code=500,
    )
