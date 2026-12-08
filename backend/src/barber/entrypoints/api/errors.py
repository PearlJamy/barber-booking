from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from barber.domain import errors

STATUS: dict[type[errors.DomainError], int] = {
    errors.NotFoundError: status.HTTP_404_NOT_FOUND,
    errors.ForbiddenError: status.HTTP_403_FORBIDDEN,
    errors.NotAuthenticatedError: status.HTTP_401_UNAUTHORIZED,
    errors.BadCredentialsError: status.HTTP_401_UNAUTHORIZED,
    errors.SlotTakenError: status.HTTP_409_CONFLICT,
    errors.NoFreeBarberError: status.HTTP_409_CONFLICT,
    errors.TooManyRequestsError: status.HTTP_429_TOO_MANY_REQUESTS,
}


def _status_for(error: errors.DomainError) -> int:
    for cls in type(error).__mro__:
        if cls in STATUS:
            return STATUS[cls]
    return status.HTTP_400_BAD_REQUEST


async def domain_error(_: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, errors.DomainError)  # noqa: S101 - registered for this type only
    return JSONResponse({"code": exc.code, "message": exc.message}, status_code=_status_for(exc))


async def validation_error(_: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, RequestValidationError)  # noqa: S101 - registered for this type only
    first = exc.errors()[0] if exc.errors() else {}
    field = ".".join(str(p) for p in first.get("loc", ())[1:])
    message = f"Проверьте поле {field}" if field else "Проверьте введённые данные"
    return JSONResponse(
        {"code": "validation_error", "message": message, "detail": exc.errors()},
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
    )


def install(app: FastAPI) -> None:
    app.add_exception_handler(errors.DomainError, domain_error)
    app.add_exception_handler(RequestValidationError, validation_error)
