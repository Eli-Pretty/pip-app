from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app import services
from app.config import get_settings
from app.game_rules import InsufficientSurplusError
from app.routes import router

app = FastAPI(title="Pip API")

# Allow the frontend (a different origin) to call this API from the browser.
app.add_middleware(
    CORSMiddleware,
    allow_origins=list(get_settings().allowed_origins),
    allow_methods=["*"],
    allow_headers=["Authorization", "Content-Type"],
)

app.include_router(router)


@app.get("/health")
def health():
    return {"status": "ok"}


# Map domain errors to HTTP status codes in one place, so services stay
# free of any web concepts.
_ERROR_STATUS = {
    services.NotFoundError: 404,
    services.AlreadyCompletedError: 409,
    services.AlreadyOwnedError: 409,
    InsufficientSurplusError: 409,
    services.InvalidTaskError: 422,
    services.UnknownUpgradeError: 422,
    services.InvalidTimezoneError: 422,
}


def _register_error_handler(error_class: type[Exception], status_code: int) -> None:
    async def handler(request: Request, exc: Exception) -> JSONResponse:
        return JSONResponse({"detail": str(exc)}, status_code=status_code)

    app.add_exception_handler(error_class, handler)


for _error_class, _status_code in _ERROR_STATUS.items():
    _register_error_handler(_error_class, _status_code)
