"""F11-1: Locust load & stress test suite for StyloAI API.

Run against a staging/local instance:
    locust -f backend/tests/load/locustfile.py --host http://localhost:8000
"""

import io
import uuid

from locust import HttpUser, between, task
from PIL import Image


def _make_webp_bytes() -> bytes:
    img = Image.new("RGB", (320, 480), color=(210, 210, 220))
    buf = io.BytesIO()
    img.save(buf, format="WEBP")
    return buf.getvalue()


_SAMPLE_SCREENSHOT = _make_webp_bytes()


class StyloApiUser(HttpUser):
    wait_time = between(0.2, 1.0)

    def on_start(self) -> None:
        self.email = f"load-{uuid.uuid4().hex[:10]}@example.com"
        self.password = "StrongPass123!"
        self.access_token = ""
        self.product_id = ""
        self.product_hash = ""

        self.client.post(
            "/api/v1/auth/register",
            json={
                "first_name": "Load",
                "last_name": "Tester",
                "email": self.email,
                "password": self.password,
                "is_adult_confirmed": True,
                "consents": [
                    {"type": "kvkk_aydinlatma", "version": "v1.0", "granted": True},
                    {"type": "acik_riza_foto", "version": "v1.0", "granted": True},
                    {"type": "yurtdisi_aktarim_ai", "version": "v1.0", "granted": True},
                ],
            },
            name="/api/v1/auth/register",
        )
        login_resp = self.client.post(
            "/api/v1/auth/login",
            json={"email": self.email, "password": self.password},
            name="/api/v1/auth/login",
        )
        if login_resp.status_code == 200:
            self.access_token = login_resp.json()["access_token"]
            headers = {"Authorization": f"Bearer {self.access_token}"}
            self.client.put(
                "/api/v1/users/me/body-profile",
                headers=headers,
                json={
                    "height_cm": 170.0,
                    "weight_kg": 62.0,
                    "chest_cm": 90.0,
                    "waist_cm": 72.0,
                    "hip_cm": 96.0,
                    "units": "cm",
                },
                name="/api/v1/users/me/body-profile",
            )
            parse_resp = self.client.post(
                "/api/v1/products/parse-screenshot",
                headers=headers,
                files={"file": ("product.webp", _SAMPLE_SCREENSHOT, "image/webp")},
                name="/api/v1/products/parse-screenshot",
            )
            if parse_resp.status_code == 200:
                data = parse_resp.json()
                self.product_id = data["id"]
                self.product_hash = data["product_hash"]

    def _headers(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {self.access_token}"}

    @task(2)
    def login_and_health(self) -> None:
        self.client.get("/health/live", name="/health/live")
        self.client.post(
            "/api/v1/auth/login",
            json={"email": self.email, "password": self.password},
            name="/api/v1/auth/login",
        )

    @task(3)
    def parse_screenshot(self) -> None:
        if not self.access_token:
            return
        self.client.post(
            "/api/v1/products/parse-screenshot",
            headers=self._headers(),
            files={"file": ("product.webp", _SAMPLE_SCREENSHOT, "image/webp")},
            name="/api/v1/products/parse-screenshot",
        )

    @task(4)
    def fit_report_cached(self) -> None:
        if not self.access_token or not self.product_id:
            return
        self.client.post(
            "/api/v1/fit/report",
            headers=self._headers(),
            json={"product_id": self.product_id},
            name="/api/v1/fit/report [cached]",
        )

    @task(2)
    def wardrobe_list(self) -> None:
        if not self.access_token:
            return
        self.client.get(
            "/api/v1/wardrobe",
            headers=self._headers(),
            name="/api/v1/wardrobe",
        )

    @task(1)
    def tryon_submit(self) -> None:
        if not self.access_token or not self.product_id:
            return
        headers = {**self._headers(), "Idempotency-Key": uuid.uuid4().hex}
        self.client.post(
            "/api/v1/try-on",
            headers=headers,
            json={"product_id": self.product_id},
            name="/api/v1/try-on",
        )
