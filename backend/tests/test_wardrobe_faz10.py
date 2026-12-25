"""Faz 10: Digital Wardrobe CRUD, pagination, saved outfits, compare, IDOR & KVKK tests."""

import uuid
from collections.abc import AsyncGenerator
from datetime import UTC, datetime

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.db.base import Base
from app.db.session import get_db_session
from app.main import create_app
from app.models.body import BodyPhoto
from app.models.fit import FitReport
from app.models.product import Product
from app.models.tryon import TryOnJob
from app.models.wardrobe import SavedOutfit, WardrobeItem
from app.services.notifications import ConsoleSmsProvider, get_sms_provider
from app.services.rate_limit import InMemoryRateLimiter, get_rate_limiter
from app.services.storage import (
    EncryptedMemoryObjectStorage,
    InMemoryPhotoArtifactCache,
    generate_vton_result_object_key,
    get_object_storage,
    get_photo_cache,
)


class Faz10Context:
    def __init__(
        self,
        client: AsyncClient,
        storage: EncryptedMemoryObjectStorage,
        session_maker: async_sessionmaker[AsyncSession],
    ) -> None:
        self.client = client
        self.storage = storage
        self.session_maker = session_maker


@pytest.fixture
async def ctx() -> AsyncGenerator[Faz10Context, None]:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:", future=True)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    session_maker = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)
    storage = EncryptedMemoryObjectStorage()
    photo_cache = InMemoryPhotoArtifactCache()
    limiter = InMemoryRateLimiter()
    sms_provider = ConsoleSmsProvider()

    app = create_app()

    async def _override_db() -> AsyncGenerator[AsyncSession, None]:
        async with session_maker() as session:
            yield session

    app.dependency_overrides[get_db_session] = _override_db
    app.dependency_overrides[get_object_storage] = lambda: storage
    app.dependency_overrides[get_photo_cache] = lambda: photo_cache
    app.dependency_overrides[get_rate_limiter] = lambda: limiter
    app.dependency_overrides[get_sms_provider] = lambda: sms_provider

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        yield Faz10Context(client=client, storage=storage, session_maker=session_maker)

    await engine.dispose()


async def _register_user(client: AsyncClient, email: str) -> tuple[dict[str, str], uuid.UUID]:
    reg = await client.post(
        "/api/v1/auth/register",
        json={
            "first_name": "Selin",
            "last_name": "Aydın",
            "email": email,
            "password": "StrongPassword!123",
            "is_adult_confirmed": True,
            "consents": [
                {"type": "kvkk_aydinlatma", "version": "v1.0", "granted": True},
                {"type": "acik_riza_foto", "version": "v1.0", "granted": True},
                {"type": "yurtdisi_aktarim_ai", "version": "v1.0", "granted": True},
            ],
        },
    )
    assert reg.status_code == 201, reg.text
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}
    me = await client.get("/api/v1/users/me", headers=headers)
    assert me.status_code == 200
    return headers, uuid.UUID(me.json()["id"])


def _sample_suggestion_card() -> dict[str, object]:
    return {
        "slot": "lower",
        "category_label_tr": "Pantolon",
        "harmony_type": "capsule_neutral",
        "harmony_label_tr": "Toprak & Ekru Nötr Dengesi",
        "target_colors": ["ekru", "toprak"],
        "primary_hex": "#F3EDE2",
        "search_query_tr": "yüksek bel ekru keten bol paça pantolon",
        "rationale_tr": "Keten gömlekle nefes alan yazlık bir kapsül uyum kurar.",
        "price_display": "Fiyatı mağazada gör",
        "is_affiliate": True,
        "affiliate_disclosure_tr": "İş birliği bağlantısı",
        "marketplace_links": [
            {
                "store_id": "trendyol",
                "store_name": "Trendyol",
                "app_deep_link": "ty://?Page=Search&Query=ekru+pantolon",
                "web_fallback_url": "https://www.trendyol.com/sr?q=ekru+pantolon",
                "is_affiliate": True,
                "affiliate_disclosure_tr": "İş birliği bağlantısı",
                "price_display": "Fiyatı mağazada gör",
            }
        ],
    }


@pytest.mark.anyio
async def test_wardrobe_upsert_filters_cursor_pagination_and_patch_delete(
    ctx: Faz10Context,
) -> None:
    headers, _ = await _register_user(ctx.client, "wardrobe_crud@stylo.ai")

    # 1. Initial creation returns 201 with upserted=False
    create_resp = await ctx.client.post(
        "/api/v1/wardrobe",
        headers=headers,
        json={
            "product_hash": "hash_keten_gomlek_01",
            "product_snapshot": {
                "title": "Ekru Oversize Keten Gömlek",
                "brand": "Stylo Studio",
                "category": "Gömlek",
                "fabric": [{"name": "keten", "pct": 100}],
                "fit": "oversize",
                "stretch": "none",
                "season_tags": ["yaz"],
            },
            "personal_note": "Tatil valizi için ideal",
            "is_favorite": True,
        },
    )
    assert create_resp.status_code == 201, create_resp.text
    created = create_resp.json()
    assert created["upserted"] is False
    assert created["category_group"] == "upper"
    assert created["season_tag"] == "yaz"
    assert created["is_favorite"] is True
    first_id = created["id"]

    # 2. Upsert with same product_hash enriches/updates instead of duplicating
    upsert_resp = await ctx.client.post(
        "/api/v1/wardrobe",
        headers=headers,
        json={
            "product_hash": "hash_keten_gomlek_01",
            "product_snapshot": {
                "title": "Ekru Oversize Keten Gömlek",
                "brand": "Stylo Studio",
                "category": "Gömlek",
                "price": 1299.0,
                "currency": "TRY",
            },
            "personal_note": "Bir beden küçük de denenebilir",
        },
    )
    assert upsert_resp.status_code == 200, upsert_resp.text
    upserted = upsert_resp.json()
    assert upserted["id"] == first_id
    assert upserted["upserted"] is True
    assert upserted["personal_note"] == "Bir beden küçük de denenebilir"
    assert upserted["is_favorite"] is True  # preserved since not sent in upsert
    assert upserted["product_snapshot"]["price"] == 1299.0
    assert upserted["product_snapshot"]["fabric"] == [{"name": "keten", "pct": 100.0}]

    # 3. Add 3 more distinct items across categories and seasons to test filters & cursor pagination
    extra_items = [
        ("hash_pantolon_02", "Yüksek Bel Gabardin Pantolon", "Pantolon", "mevsimlik", False),
        ("hash_elbise_03", "Zümrüt Yeşili Midi Elbise", "Elbise", "yaz", True),
        ("hash_kaban_04", "Kaşe Kruvaze Kaban", "Kaban", "kis", False),
    ]
    for p_hash, title, cat, season, fav in extra_items:
        r = await ctx.client.post(
            "/api/v1/wardrobe",
            headers=headers,
            json={
                "product_hash": p_hash,
                "product_snapshot": {"title": title, "category": cat},
                "season_tag": season,
                "is_favorite": fav,
            },
        )
        assert r.status_code == 201

    # Filter by category (dress)
    dress_list = await ctx.client.get(
        "/api/v1/wardrobe",
        headers=headers,
        params={"category": "dress"},
    )
    assert dress_list.status_code == 200
    assert len(dress_list.json()["items"]) == 1
    assert dress_list.json()["items"][0]["product_hash"] == "hash_elbise_03"

    # Filter by favorite + season_tag
    fav_summer = await ctx.client.get(
        "/api/v1/wardrobe",
        headers=headers,
        params={"is_favorite": "true", "season_tag": "yaz"},
    )
    assert fav_summer.status_code == 200
    assert {i["product_hash"] for i in fav_summer.json()["items"]} == {
        "hash_keten_gomlek_01",
        "hash_elbise_03",
    }

    # Cursor pagination across all 4 items with limit=2
    page1 = await ctx.client.get("/api/v1/wardrobe", headers=headers, params={"limit": 2})
    assert page1.status_code == 200
    p1 = page1.json()
    assert len(p1["items"]) == 2
    assert p1["has_more"] is True
    assert p1["next_cursor"] is not None

    page2 = await ctx.client.get(
        "/api/v1/wardrobe",
        headers=headers,
        params={"limit": 2, "cursor": p1["next_cursor"]},
    )
    assert page2.status_code == 200
    p2 = page2.json()
    assert len(p2["items"]) == 2
    assert p2["has_more"] is False
    assert p2["next_cursor"] is None

    seen_ids = [i["id"] for i in p1["items"]] + [i["id"] for i in p2["items"]]
    assert len(seen_ids) == 4
    assert len(set(seen_ids)) == 4

    # PATCH note, favorite, season_tag
    patch_resp = await ctx.client.patch(
        f"/api/v1/wardrobe/{first_id}",
        headers=headers,
        json={
            "is_favorite": False,
            "personal_note": "Ofis için ayrıldı",
            "season_tag": "mevsimlik",
        },
    )
    assert patch_resp.status_code == 200
    patched = patch_resp.json()
    assert patched["is_favorite"] is False
    assert patched["personal_note"] == "Ofis için ayrıldı"
    assert patched["season_tag"] == "mevsimlik"

    # DELETE removes item
    del_resp = await ctx.client.delete(f"/api/v1/wardrobe/{first_id}", headers=headers)
    assert del_resp.status_code == 204
    after_del = await ctx.client.get("/api/v1/wardrobe", headers=headers)
    assert len(after_del.json()["items"]) == 3


@pytest.mark.anyio
async def test_saved_outfits_crud_and_anchor_cascade(ctx: Faz10Context) -> None:
    headers, _ = await _register_user(ctx.client, "outfits_saved@stylo.ai")

    anchor_resp = await ctx.client.post(
        "/api/v1/wardrobe",
        headers=headers,
        json={
            "product_hash": "hash_anchor_blazer",
            "product_snapshot": {"title": "Lacivert Kruvaze Blazer", "category": "Blazer"},
        },
    )
    assert anchor_resp.status_code == 201
    anchor_id = anchor_resp.json()["id"]

    save_resp = await ctx.client.post(
        "/api/v1/outfits/saved",
        headers=headers,
        json={
            "title": "Pazartesi Ofis Kapsülü",
            "anchor_wardrobe_item_id": anchor_id,
            "occasion": "office",
            "is_favorite": True,
            "suggestions": [_sample_suggestion_card()],
        },
    )
    assert save_resp.status_code == 201, save_resp.text
    saved = save_resp.json()
    outfit_id = saved["id"]
    assert saved["anchor_title"] == "Lacivert Kruvaze Blazer"
    assert saved["anchor_category_group"] == "outerwear"

    list_resp = await ctx.client.get("/api/v1/outfits/saved", headers=headers)
    assert list_resp.status_code == 200
    assert len(list_resp.json()["items"]) == 1

    # Create a second outfit to verify cascade when anchor wardrobe item is deleted
    second_resp = await ctx.client.post(
        "/api/v1/outfits/saved",
        headers=headers,
        json={
            "title": "Akşam Yemeği Kombini",
            "anchor_wardrobe_item_id": anchor_id,
            "occasion": "evening",
            "is_favorite": False,
            "suggestions": [_sample_suggestion_card()],
        },
    )
    assert second_resp.status_code == 201

    # Direct delete of first saved outfit
    del_outfit = await ctx.client.delete(f"/api/v1/outfits/saved/{outfit_id}", headers=headers)
    assert del_outfit.status_code == 204

    remaining = await ctx.client.get("/api/v1/outfits/saved", headers=headers)
    assert len(remaining.json()["items"]) == 1

    # Deleting anchor wardrobe item cascades remaining saved outfit
    del_anchor = await ctx.client.delete(f"/api/v1/wardrobe/{anchor_id}", headers=headers)
    assert del_anchor.status_code == 204

    after_anchor_del = await ctx.client.get("/api/v1/outfits/saved", headers=headers)
    assert after_anchor_del.json()["items"] == []


@pytest.mark.anyio
async def test_side_by_side_compare_with_fit_report_warnings_and_fresh_15m_vton_url(
    ctx: Faz10Context,
) -> None:
    headers, user_id = await _register_user(ctx.client, "compare_user@stylo.ai")

    now = datetime.now(UTC)
    async with ctx.session_maker() as session:
        p_left = Product(
            product_hash="hash_cmp_left",
            title="Beyaz %100 Keten Gömlek",
            brand="BrandA",
            category="upper",
            fabric_json=[{"name": "keten", "pct": 100.0}],
            fit="regular",
            stretch="none",
            season_tags_json=["yaz"],
            source="link_jsonld",
            confidence=0.95,
        )
        p_right = Product(
            product_hash="hash_cmp_right",
            title="Lacivert Polyester Gömlek",
            brand="BrandB",
            category="upper",
            fabric_json=[{"name": "polyester", "pct": 85.0}, {"name": "elastan", "pct": 15.0}],
            fit="slim",
            stretch="low",
            season_tags_json=["mevsimlik"],
            source="link_jsonld",
            confidence=0.92,
        )
        photo = BodyPhoto(
            user_id=user_id,
            object_key=f"u/{user_id}/body.webp",
            width=640,
            height=960,
            size_bytes=2048,
            content_type="image/webp",
            sha256="a" * 64,
            created_at=now,
            updated_at=now,
        )
        session.add_all([p_left, p_right, photo])
        await session.flush()

        rep_left = FitReport(
            user_id=user_id,
            product_id=p_left.id,
            product_hash=p_left.product_hash,
            profile_version="pv1",
            recommended_size="M",
            alternative_size="L",
            is_estimated_chart=False,
            size_scheme="alpha",
            score=91,
            region_fit_json={
                "recommended": {
                    "chest": {"delta_cm": 4.0, "label": "ideal"},
                    "waist": {"delta_cm": 3.5, "label": "ideal"},
                }
            },
            reasons_json={
                "why_it_fits": ["Göğüs hattında dengeli."],
                "watch_outs": [],
                "size_advice": "M beden ideal.",
            },
            warnings_json=[
                {
                    "code": "NATURAL_FIBER_SHRINKAGE",
                    "severity": "warning",
                    "message_tr": (
                        "Esnemeyen doğal lif yıkamada çekebilir; bir beden büyük düşünün."
                    ),
                }
            ],
            prompt_version="fit_explanation_v1",
        )
        rep_right = FitReport(
            user_id=user_id,
            product_id=p_right.id,
            product_hash=p_right.product_hash,
            profile_version="pv1",
            recommended_size="L",
            alternative_size=None,
            is_estimated_chart=True,
            size_scheme="alpha",
            score=78,
            region_fit_json={
                "recommended": {
                    "chest": {"delta_cm": 1.0, "label": "tight"},
                    "waist": {"delta_cm": 2.0, "label": "ideal"},
                }
            },
            reasons_json={
                "why_it_fits": [],
                "watch_outs": ["Dar kalıp."],
                "size_advice": "L beden seçin.",
            },
            warnings_json=[
                {
                    "code": "SYNTHETIC_HEAT_RISK",
                    "severity": "warning",
                    "message_tr": "Yüksek sentetik oranı sıcak havada terletebilir.",
                }
            ],
            prompt_version="fit_explanation_v1",
        )
        job_id = uuid.uuid4()
        vton_key = generate_vton_result_object_key(user_id, job_id)
        await ctx.storage.put_private_object(object_key=vton_key, data=b"RIFFxxxxWEBPVP8 ")
        vton_job = TryOnJob(
            id=job_id,
            user_id=user_id,
            body_photo_id=photo.id,
            body_photo_hash="a" * 64,
            product_id=p_left.id,
            product_hash=p_left.product_hash,
            garment_category="upper_body",
            idempotency_key="idem-compare-left-01",
            status="done",
            stage="done",
            provider_name="fake",
            result_object_key=vton_key,
            cost_units=1,
            quota_settled=True,
        )
        session.add_all([rep_left, rep_right, vton_job])
        await session.commit()
        p_left_id = str(p_left.id)
        p_right_id = str(p_right.id)

    w_left = await ctx.client.post(
        "/api/v1/wardrobe",
        headers=headers,
        json={"product_id": p_left_id},
    )
    w_right = await ctx.client.post(
        "/api/v1/wardrobe",
        headers=headers,
        json={"product_id": p_right_id},
    )
    assert w_left.status_code == 201
    assert w_right.status_code == 201
    left_wid = w_left.json()["id"]
    right_wid = w_right.json()["id"]

    # Comparing an item against itself returns 422
    same_cmp = await ctx.client.get(
        "/api/v1/wardrobe/compare",
        headers=headers,
        params={"left_id": left_wid, "right_id": left_wid},
    )
    assert same_cmp.status_code == 422
    assert same_cmp.json()["error"]["code"] == "COMPARE_SAME_ITEM"

    cmp_resp = await ctx.client.get(
        "/api/v1/wardrobe/compare",
        headers=headers,
        params={"left_id": left_wid, "right_id": right_wid},
    )
    assert cmp_resp.status_code == 200, cmp_resp.text
    cmp_data = cmp_resp.json()

    assert cmp_data["score_delta"] == 13
    assert cmp_data["left"]["fit_score"] == 91
    assert cmp_data["left"]["recommended_size"] == "M"
    assert cmp_data["right"]["fit_score"] == 78
    assert cmp_data["right"]["recommended_size"] == "L"
    assert cmp_data["left"]["tryon_presigned_url"] is not None
    assert "X-Amz-Expires=900" in cmp_data["left"]["tryon_presigned_url"]
    assert cmp_data["left"]["tryon_expires_in_seconds"] == 900
    assert cmp_data["right"]["tryon_presigned_url"] is None

    chest_diff = next(d for d in cmp_data["regional_deltas"] if d["region"] == "chest")
    assert chest_diff["region_label_tr"] == "Göğüs"
    assert chest_diff["left_delta_cm"] == 4.0
    assert chest_diff["right_delta_cm"] == 1.0
    assert chest_diff["difference_cm"] == 3.0
    assert cmp_data["left"]["warnings"][0]["code"] == "NATURAL_FIBER_SHRINKAGE"
    assert cmp_data["right"]["warnings"][0]["code"] == "SYNTHETIC_HEAT_RISK"


@pytest.mark.anyio
async def test_user_isolation_idor_and_kvkk_cascade_deletes(ctx: Faz10Context) -> None:
    headers_a, user_a_id = await _register_user(ctx.client, "user_a@stylo.ai")
    headers_b, user_b_id = await _register_user(ctx.client, "user_b@stylo.ai")

    # User A and User B create wardrobe items and saved outfits
    item_a_resp = await ctx.client.post(
        "/api/v1/wardrobe",
        headers=headers_a,
        json={
            "product_hash": "shared_product_hash",
            "product_snapshot": {"title": "Siyah Blazer Ceket", "category": "Ceket"},
            "personal_note": "User A özel notu",
        },
    )
    item_b_resp = await ctx.client.post(
        "/api/v1/wardrobe",
        headers=headers_b,
        json={
            "product_hash": "shared_product_hash",
            "product_snapshot": {"title": "Siyah Blazer Ceket", "category": "Ceket"},
            "personal_note": "User B özel notu",
        },
    )
    assert item_a_resp.status_code == 201
    assert item_b_resp.status_code == 201
    item_a_id = item_a_resp.json()["id"]
    item_b_id = item_b_resp.json()["id"]
    assert item_a_id != item_b_id

    outfit_b_resp = await ctx.client.post(
        "/api/v1/outfits/saved",
        headers=headers_b,
        json={
            "title": "User B Ofis Kombini",
            "anchor_wardrobe_item_id": item_b_id,
            "occasion": "office",
            "suggestions": [_sample_suggestion_card()],
        },
    )
    assert outfit_b_resp.status_code == 201
    outfit_b_id = outfit_b_resp.json()["id"]

    # Create a FitReport owned by User B to verify cross-user fit_report_id link returns 403
    async with ctx.session_maker() as session:
        prod_b = Product(
            product_hash="hash_only_b",
            title="User B Elbise",
            category="dress",
            source="link_jsonld",
            confidence=0.9,
        )
        session.add(prod_b)
        await session.flush()
        report_b = FitReport(
            user_id=user_b_id,
            product_id=prod_b.id,
            product_hash=prod_b.product_hash,
            profile_version="pvb",
            recommended_size="S",
            score=85,
            region_fit_json={"recommended": {}},
            reasons_json={},
            warnings_json=[],
            prompt_version="v1",
        )
        session.add(report_b)
        await session.commit()
        report_b_id = str(report_b.id)

    # IDOR checks: User A MUST NOT read, patch, delete, anchor, link, or compare User B's resources
    list_a = await ctx.client.get("/api/v1/wardrobe", headers=headers_a)
    assert [i["id"] for i in list_a.json()["items"]] == [item_a_id]

    outfits_a = await ctx.client.get("/api/v1/outfits/saved", headers=headers_a)
    assert outfits_a.json()["items"] == []

    patch_idor = await ctx.client.patch(
        f"/api/v1/wardrobe/{item_b_id}",
        headers=headers_a,
        json={"personal_note": "IDOR denemesi"},
    )
    assert patch_idor.status_code == 404

    del_item_idor = await ctx.client.delete(f"/api/v1/wardrobe/{item_b_id}", headers=headers_a)
    assert del_item_idor.status_code == 404

    link_report_idor = await ctx.client.patch(
        f"/api/v1/wardrobe/{item_a_id}",
        headers=headers_a,
        json={"fit_report_id": report_b_id},
    )
    assert link_report_idor.status_code == 403

    save_outfit_idor = await ctx.client.post(
        "/api/v1/outfits/saved",
        headers=headers_a,
        json={
            "title": "IDOR Kombin",
            "anchor_wardrobe_item_id": item_b_id,
            "occasion": "casual",
            "suggestions": [_sample_suggestion_card()],
        },
    )
    assert save_outfit_idor.status_code == 404

    del_outfit_idor = await ctx.client.delete(
        f"/api/v1/outfits/saved/{outfit_b_id}",
        headers=headers_a,
    )
    assert del_outfit_idor.status_code == 404

    cmp_idor = await ctx.client.get(
        "/api/v1/wardrobe/compare",
        headers=headers_a,
        params={"left_id": item_a_id, "right_id": item_b_id},
    )
    assert cmp_idor.status_code == 404

    # Add a saved outfit for User A, then test KVKK DELETE /api/v1/users/me/data cascade
    outfit_a_resp = await ctx.client.post(
        "/api/v1/outfits/saved",
        headers=headers_a,
        json={
            "title": "User A Günlük Kombin",
            "anchor_wardrobe_item_id": item_a_id,
            "occasion": "casual",
            "suggestions": [_sample_suggestion_card()],
        },
    )
    assert outfit_a_resp.status_code == 201

    clear_data_a = await ctx.client.delete("/api/v1/users/me/data", headers=headers_a)
    assert clear_data_a.status_code == 204

    assert (await ctx.client.get("/api/v1/wardrobe", headers=headers_a)).json()["items"] == []
    assert (await ctx.client.get("/api/v1/outfits/saved", headers=headers_a)).json()["items"] == []

    # Re-add item + outfit for User A, then test DELETE /api/v1/users/me account deletion cascade
    item_a2 = await ctx.client.post(
        "/api/v1/wardrobe",
        headers=headers_a,
        json={
            "product_hash": "hash_a_second",
            "product_snapshot": {"title": "Bej Trençkot", "category": "Trençkot"},
        },
    )
    assert item_a2.status_code == 201
    outfit_a2 = await ctx.client.post(
        "/api/v1/outfits/saved",
        headers=headers_a,
        json={
            "title": "Sonbahar Trençkot Kombini",
            "anchor_wardrobe_item_id": item_a2.json()["id"],
            "occasion": "casual",
            "suggestions": [_sample_suggestion_card()],
        },
    )
    assert outfit_a2.status_code == 201

    del_account_a = await ctx.client.delete("/api/v1/users/me", headers=headers_a)
    assert del_account_a.status_code == 204

    # Verify DB has zero rows for User A while User B's rows remain intact
    async with ctx.session_maker() as session:
        a_items = (
            await session.execute(select(WardrobeItem).where(WardrobeItem.user_id == user_a_id))
        ).scalars().all()
        a_outfits = (
            await session.execute(select(SavedOutfit).where(SavedOutfit.user_id == user_a_id))
        ).scalars().all()
        b_items = (
            await session.execute(select(WardrobeItem).where(WardrobeItem.user_id == user_b_id))
        ).scalars().all()
        b_outfits = (
            await session.execute(select(SavedOutfit).where(SavedOutfit.user_id == user_b_id))
        ).scalars().all()

        assert a_items == []
        assert a_outfits == []
        assert len(b_items) == 1
        assert len(b_outfits) == 1
