from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.core.request_id import REQUEST_ID_HEADER, get_request_id

HTTP_STATUS_ERROR_MAP: dict[int, tuple[str, str]] = {
    400: ("BAD_REQUEST", "Geçersiz istek gönderildi."),
    401: ("UNAUTHORIZED", "Oturum doğrulaması başarısız veya süresi dolmuş."),
    403: ("FORBIDDEN", "Bu işlem için yetkiniz bulunmuyor."),
    404: ("NOT_FOUND", "İstenen kaynak bulunamadı."),
    405: ("METHOD_NOT_ALLOWED", "Bu uç nokta için kullanılan HTTP metodu desteklenmiyor."),
    409: ("CONFLICT", "İstek mevcut kayıt durumuyla çakışıyor."),
    413: ("PAYLOAD_TOO_LARGE", "Gönderilen veri boyutu izin verilen sınırı aşıyor."),
    422: ("VALIDATION_ERROR", "Geçersiz istek verisi gönderildi."),
    429: ("RATE_LIMITED", "Çok fazla istek gönderildi, lütfen biraz sonra tekrar deneyin."),
    500: ("INTERNAL_ERROR", "Beklenmeyen bir sunucu hatası oluştu."),
}


class ErrorDetail(BaseModel):
    code: str
    message: str
    request_id: str
    missing_fields: list[str] | None = None


class ErrorEnvelope(BaseModel):
    error: ErrorDetail


class AppError(Exception):
    def __init__(
        self,
        code: str,
        message: str,
        status_code: int = 400,
        *,
        missing_fields: list[str] | None = None,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.status_code = status_code
        self.missing_fields = list(missing_fields) if missing_fields is not None else None


def build_error_response(
    request: Request,
    *,
    status_code: int,
    code: str,
    message: str,
    missing_fields: list[str] | None = None,
) -> JSONResponse:
    req_id = get_request_id(request)
    payload = ErrorEnvelope(
        error=ErrorDetail(
            code=code,
            message=message,
            request_id=req_id,
            missing_fields=missing_fields,
        )
    ).model_dump(exclude_none=True)
    return JSONResponse(
        status_code=status_code,
        content=payload,
        headers={REQUEST_ID_HEADER: req_id},
    )


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def handle_app_error(request: Request, exc: AppError) -> JSONResponse:
        return build_error_response(
            request,
            status_code=exc.status_code,
            code=exc.code,
            message=exc.message,
            missing_fields=exc.missing_fields,
        )

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(
        request: Request,
        _exc: RequestValidationError,
    ) -> JSONResponse:
        code, message = HTTP_STATUS_ERROR_MAP[422]
        return build_error_response(
            request,
            status_code=422,
            code=code,
            message=message,
        )

    @app.exception_handler(StarletteHTTPException)
    async def handle_http_exception(
        request: Request,
        exc: StarletteHTTPException,
    ) -> JSONResponse:
        default_code, default_message = HTTP_STATUS_ERROR_MAP.get(
            exc.status_code,
            ("HTTP_ERROR", "İstek işlenirken bir hata oluştu."),
        )
        # Keep Turkish custom messages while replacing Starlette's default English strings.
        default_english_phrases = {
            "Not Found",
            "Method Not Allowed",
            "Unauthorized",
            "Forbidden",
            "Bad Request",
        }
        detail_str = exc.detail if isinstance(exc.detail, str) else ""
        message = (
            detail_str
            if detail_str and detail_str not in default_english_phrases
            else default_message
        )
        return build_error_response(
            request,
            status_code=exc.status_code,
            code=default_code,
            message=message,
        )

    @app.exception_handler(Exception)
    async def handle_unexpected_error(request: Request, exc: Exception) -> JSONResponse:
        from app.core.telemetry import capture_sanitized_exception

        capture_sanitized_exception(
            exc,
            context={
                "path": request.url.path,
                "method": request.method,
                "request_id": get_request_id(request),
            },
        )
        code, message = HTTP_STATUS_ERROR_MAP[500]
        return build_error_response(
            request,
            status_code=500,
            code=code,
            message=message,
        )
