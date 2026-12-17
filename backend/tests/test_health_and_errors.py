from fastapi import Query
from httpx import ASGITransport, AsyncClient

from app.core.errors import AppError
from app.core.request_id import REQUEST_ID_HEADER
from app.main import create_app


async def test_health_endpoint_returns_ok_and_request_id() -> None:
    app = create_app()
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "service": "styloai-api",
        "version": "0.1.0",
    }
    req_id = response.headers.get(REQUEST_ID_HEADER)
    assert req_id is not None
    assert req_id.startswith("req_")


async def test_request_id_header_is_preserved_when_provided() -> None:
    app = create_app()
    transport = ASGITransport(app=app)
    custom_id = "req_client_trace_12345"
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/health", headers={REQUEST_ID_HEADER: custom_id})

    assert response.status_code == 200
    assert response.headers.get(REQUEST_ID_HEADER) == custom_id


async def test_not_found_returns_standard_error_envelope() -> None:
    app = create_app()
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/unknown-endpoint", headers={REQUEST_ID_HEADER: "req_404"})

    assert response.status_code == 404
    assert response.headers.get(REQUEST_ID_HEADER) == "req_404"
    body = response.json()
    assert body == {
        "error": {
            "code": "NOT_FOUND",
            "message": "İstenen kaynak bulunamadı.",
            "request_id": "req_404",
        }
    }


async def test_app_error_and_validation_error_use_standard_envelope() -> None:
    app = create_app()

    @app.get("/_test/app-error")
    async def trigger_app_error() -> None:
        raise AppError(
            code="QUOTA_EXCEEDED",
            message="Günlük deneme limitinize ulaştınız.",
            status_code=429,
        )

    @app.get("/_test/validation")
    async def trigger_validation(limit: int = Query(..., ge=1)) -> dict[str, int]:
        return {"limit": limit}

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        app_err_res = await client.get(
            "/_test/app-error",
            headers={REQUEST_ID_HEADER: "req_quota"},
        )
        val_err_res = await client.get(
            "/_test/validation?limit=0",
            headers={REQUEST_ID_HEADER: "req_val"},
        )

    assert app_err_res.status_code == 429
    assert app_err_res.json() == {
        "error": {
            "code": "QUOTA_EXCEEDED",
            "message": "Günlük deneme limitinize ulaştınız.",
            "request_id": "req_quota",
        }
    }

    assert val_err_res.status_code == 422
    assert val_err_res.json() == {
        "error": {
            "code": "VALIDATION_ERROR",
            "message": "Geçersiz istek verisi gönderildi.",
            "request_id": "req_val",
        }
    }
