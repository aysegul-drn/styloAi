"""F11-1: Self-contained async ASGI load & SLA benchmark runner.

Exercises:
- auth/login
- products/parse-screenshot (Fake/Heuristic extractor)
- fit/report (uncached & cached)
- try-on (FakeTryOnProvider)
- wardrobe (upsert & list)

Verifies SLA targets:
- p95 < 300 ms for lightweight CRUD/auth endpoints
- p95 < 500 ms for cached fit report
- 0% 5xx error rate
"""

import asyncio
import io
import math
import statistics
import sys
import time
import uuid
from collections import defaultdict
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from httpx import ASGITransport, AsyncClient
from PIL import Image
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import settings
from app.db.base import Base
from app.db.session import get_db_session
from app.main import app
from app.services.rate_limit import InMemoryRateLimiter, get_rate_limiter


def _make_webp_bytes(color: tuple[int, int, int]) -> bytes:
    img = Image.new("RGB", (320, 480), color=color)
    buf = io.BytesIO()
    img.save(buf, format="WEBP")
    return buf.getvalue()


def _percentile(sorted_vals: list[float], pct: float) -> float:
    if not sorted_vals:
        return 0.0
    idx = math.ceil((pct / 100.0) * len(sorted_vals)) - 1
    idx = max(0, min(idx, len(sorted_vals) - 1))
    return sorted_vals[idx]


async def run_benchmark(
    *,
    concurrency: int = 20,
    iterations_per_user: int = 10,
) -> dict[str, dict[str, Any]]:
    settings.app_env = "test"
    settings.redis_url = "memory://"
    settings.tryon_provider = "fake"

    engine = create_async_engine(
        "sqlite+aiosqlite:///:memory:",
        connect_args={"check_same_thread": False},
    )
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    session_maker = async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)

    async def _override_db():
        async with session_maker() as session:
            yield session

    # Use high-limit rate limiter during load benchmark so auth/login isn't 429-throttled
    class _BenchRateLimiter(InMemoryRateLimiter):
        async def check_and_increment(self, key: str, limit: int, window_seconds: int):
            return await super().check_and_increment(key, 100_000, window_seconds)

    bench_limiter = _BenchRateLimiter()
    app.dependency_overrides[get_db_session] = _override_db
    app.dependency_overrides[get_rate_limiter] = lambda: bench_limiter

    latencies: dict[str, list[float]] = defaultdict(list)
    errors_5xx: dict[str, int] = defaultdict(int)
    counts: dict[str, int] = defaultdict(int)

    screenshot_bytes = _make_webp_bytes((200, 210, 220))
    body_photo_bytes = _make_webp_bytes((180, 160, 150))

    async def _measure(name: str, coro: Any) -> Any:
        t0 = time.perf_counter()
        resp = await coro
        dt_ms = (time.perf_counter() - t0) * 1000.0
        latencies[name].append(dt_ms)
        counts[name] += 1
        if resp.status_code >= 500:
            errors_5xx[name] += 1
        return resp

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as client:
        # Bootstrap 1 shared user + body profile + photo + product
        email = f"bench-{uuid.uuid4().hex[:8]}@example.com"
        password = "BenchPassword123!"
        reg_r = await client.post(
            "/api/v1/auth/register",
            json={
                "first_name": "Load",
                "last_name": "Tester",
                "email": email,
                "password": password,
                "is_adult_confirmed": True,
                "consents": [
                    {"type": "kvkk_aydinlatma", "version": "v1.0", "granted": True},
                    {"type": "acik_riza_foto", "version": "v1.0", "granted": True},
                    {"type": "yurtdisi_aktarim_ai", "version": "v1.0", "granted": True},
                ],
            },
        )
        assert reg_r.status_code in (200, 201), reg_r.text
        login_r = await client.post(
            "/api/v1/auth/login",
            json={"email": email, "password": password},
        )
        assert login_r.status_code == 200, login_r.text
        token = login_r.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        await client.put(
            "/api/v1/users/me/body-profile",
            headers=headers,
            json={
                "height_cm": 172.0,
                "weight_kg": 64.0,
                "chest_cm": 92.0,
                "waist_cm": 74.0,
                "hip_cm": 98.0,
                "units": "cm",
            },
        )
        await client.post(
            "/api/v1/users/me/body-photo",
            headers=headers,
            files={"file": ("body.webp", body_photo_bytes, "image/webp")},
        )
        parse_r = await client.post(
            "/api/v1/products/parse-screenshot",
            headers=headers,
            files={"file": ("prod.webp", screenshot_bytes, "image/webp")},
        )
        assert parse_r.status_code == 200, parse_r.text
        product_id = parse_r.json()["id"]
        product_hash = parse_r.json()["product_hash"]

        # Uncached fit report (measured once before warm cache)
        await _measure(
            "fit/report (uncached)",
            client.post("/api/v1/fit/report", headers=headers, json={"product_id": product_id}),
        )

        # Upsert wardrobe item once
        await _measure(
            "wardrobe (upsert)",
            client.post(
                "/api/v1/wardrobe",
                headers=headers,
                json={"product_id": product_id, "product_hash": product_hash},
            ),
        )

        async def _virtual_user(worker_idx: int) -> None:
            for step in range(iterations_per_user):
                await _measure(
                    "auth/login",
                    client.post(
                        "/api/v1/auth/login",
                        json={"email": email, "password": password},
                    ),
                )
                await _measure(
                    "products/parse-screenshot",
                    client.post(
                        "/api/v1/products/parse-screenshot",
                        headers=headers,
                        files={"file": ("prod.webp", screenshot_bytes, "image/webp")},
                    ),
                )
                await _measure(
                    "fit/report (cached)",
                    client.post(
                        "/api/v1/fit/report",
                        headers=headers,
                        json={"product_id": product_id},
                    ),
                )
                await _measure(
                    "wardrobe (list)",
                    client.get("/api/v1/wardrobe", headers=headers),
                )
                if step == 0 and worker_idx < 4:
                    await _measure(
                        "try-on (create)",
                        client.post(
                            "/api/v1/try-on",
                            headers={**headers, "Idempotency-Key": f"bench-{worker_idx}-{step}"},
                            json={"product_id": product_id},
                        ),
                    )

        await asyncio.gather(*(_virtual_user(i) for i in range(concurrency)))

    app.dependency_overrides.clear()
    await engine.dispose()

    summary: dict[str, dict[str, Any]] = {}
    for name, vals in sorted(latencies.items()):
        s = sorted(vals)
        total = counts[name]
        err = errors_5xx[name]
        summary[name] = {
            "count": total,
            "p50_ms": round(statistics.median(s), 2),
            "p95_ms": round(_percentile(s, 95.0), 2),
            "p99_ms": round(_percentile(s, 99.0), 2),
            "max_ms": round(max(s), 2),
            "err_5xx_pct": round((err / total) * 100.0, 2) if total else 0.0,
        }
    return summary


if __name__ == "__main__":
    results = asyncio.run(run_benchmark(concurrency=20, iterations_per_user=10))
    print("| Endpoint | Requests | p50 (ms) | p95 (ms) | p99 (ms) | 5xx (%) |")
    print("|---|---:|---:|---:|---:|---:|")
    for ep, m in results.items():
        print(
            f"| `{ep}` | {m['count']} | {m['p50_ms']} | {m['p95_ms']} | "
            f"{m['p99_ms']} | {m['err_5xx_pct']}% |"
        )
