"""F9-4: Configurable marketplace search URLs, app deep links, and affiliate policy."""

from dataclasses import dataclass
from urllib.parse import quote_plus

from app.core.config import settings
from app.schemas.outfit import (
    AFFILIATE_DISCLOSURE_TR,
    PRICE_DISPLAY_TR,
    OutfitMarketplaceLink,
)


@dataclass(frozen=True)
class MarketplaceTemplate:
    store_id: str
    store_name: str
    web_search_template: str
    app_deep_link_template: str
    affiliate_query_param: str = ""


def _default_templates() -> tuple[MarketplaceTemplate, ...]:
    return (
        MarketplaceTemplate(
            store_id="trendyol",
            store_name="Trendyol",
            web_search_template="https://www.trendyol.com/sr?q={query}",
            app_deep_link_template="ty://?Page=Search&Query={query}",
            affiliate_query_param=settings.affiliate_trendyol_param.strip(),
        ),
        MarketplaceTemplate(
            store_id="hepsiburada",
            store_name="Hepsiburada",
            web_search_template="https://www.hepsiburada.com/ara?q={query}",
            app_deep_link_template="hepsiburada://search?q={query}",
            affiliate_query_param=settings.affiliate_hepsiburada_param.strip(),
        ),
        MarketplaceTemplate(
            store_id="boyner",
            store_name="Boyner",
            web_search_template="https://www.boyner.com.tr/arama?q={query}",
            app_deep_link_template="boyner://search?q={query}",
            affiliate_query_param=settings.affiliate_boyner_param.strip(),
        ),
    )


def _append_affiliate_param(url: str, param: str) -> tuple[str, bool]:
    if not param:
        return url, False
    cleaned = param.lstrip("?&")
    separator = "&" if "?" in url else "?"
    return f"{url}{separator}{cleaned}", True


def build_marketplace_links(
    search_query_tr: str,
    *,
    affiliate_enabled: bool | None = None,
    templates: tuple[MarketplaceTemplate, ...] | None = None,
) -> list[OutfitMarketplaceLink]:
    """Build URL-encoded official marketplace search links with transparent pricing/affiliate."""
    encoded_query = quote_plus(search_query_tr.strip())
    is_aff_global = settings.affiliate_enabled if affiliate_enabled is None else affiliate_enabled
    active_templates = templates if templates is not None else _default_templates()

    links: list[OutfitMarketplaceLink] = []
    for tpl in active_templates:
        web_url = tpl.web_search_template.format(query=encoded_query)
        deep_link = tpl.app_deep_link_template.format(query=encoded_query)
        is_affiliate = False
        if is_aff_global and tpl.affiliate_query_param:
            web_url, is_affiliate = _append_affiliate_param(web_url, tpl.affiliate_query_param)
        links.append(
            OutfitMarketplaceLink(
                store_id=tpl.store_id,
                store_name=tpl.store_name,
                app_deep_link=deep_link,
                web_fallback_url=web_url,
                is_affiliate=is_affiliate,
                affiliate_disclosure_tr=AFFILIATE_DISCLOSURE_TR if is_affiliate else None,
                price_display=PRICE_DISPLAY_TR,
            )
        )
    return links
