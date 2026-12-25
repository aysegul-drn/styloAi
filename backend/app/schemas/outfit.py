import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.product import ParsedProductPayload

OutfitOccasion = Literal["casual", "office", "evening"]
OutfitSeason = Literal["yaz", "kis", "mevsimlik"]
OutfitSlot = Literal["upper", "lower", "shoes", "bag", "outerwear"]
HarmonyType = Literal["complementary", "analogous", "monochromatic", "capsule_neutral"]
AnchorCategoryGroup = Literal["upper", "lower", "dress", "outerwear"]

PRICE_DISPLAY_TR = "Fiyatı mağazada gör"
AFFILIATE_DISCLOSURE_TR = (
    "İş birliği bağlantısı — bu bağlantıdan alışveriş yaparsanız "
    "ek ücret ödemeden uygulamamıza destek olabilirsiniz."
)


class OutfitMarketplaceLink(BaseModel):
    store_id: str
    store_name: str
    app_deep_link: str
    web_fallback_url: str
    is_affiliate: bool
    affiliate_disclosure_tr: str | None = None
    price_display: str = PRICE_DISPLAY_TR


class OutfitSuggestionCard(BaseModel):
    slot: OutfitSlot
    category_label_tr: str
    harmony_type: HarmonyType
    harmony_label_tr: str
    target_colors: list[str] = Field(min_length=1)
    primary_hex: str
    search_query_tr: str = Field(min_length=2, max_length=120)
    rationale_tr: str = Field(min_length=2, max_length=280)
    price_display: str = PRICE_DISPLAY_TR
    is_affiliate: bool = False
    affiliate_disclosure_tr: str | None = None
    marketplace_links: list[OutfitMarketplaceLink] = Field(min_length=1)


class OutfitRecommendRequest(BaseModel):
    product_hash: str | None = Field(default=None, min_length=4, max_length=64)
    product: ParsedProductPayload | None = None
    dominant_color: str | None = Field(default=None, max_length=64)
    occasion: OutfitOccasion = "casual"
    season: OutfitSeason | None = None


class OutfitRecommendResponse(BaseModel):
    product_hash: str
    anchor_category: Literal["upper", "lower", "dress", "outerwear"]
    dominant_color: str
    anchor_hex: str
    occasion: OutfitOccasion
    season: OutfitSeason
    query_source: Literal["llm", "fallback"]
    cache_hit: bool = False
    items: list[OutfitSuggestionCard] = Field(min_length=3, max_length=3)


class SavedOutfitCreateRequest(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    anchor_wardrobe_item_id: uuid.UUID
    suggestions: list[OutfitSuggestionCard] = Field(min_length=1, max_length=6)
    occasion: OutfitOccasion = "casual"
    is_favorite: bool = False


class SavedOutfitResponse(BaseModel):
    id: str
    title: str
    anchor_wardrobe_item_id: str
    anchor_title: str | None = None
    anchor_category_group: AnchorCategoryGroup | None = None
    suggestions: list[OutfitSuggestionCard]
    occasion: OutfitOccasion
    is_favorite: bool
    created_at: datetime


class SavedOutfitListResponse(BaseModel):
    items: list[SavedOutfitResponse]
