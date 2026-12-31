import { normalizeProductUrl } from '../engine/fitEngine';

export interface ExtractedLinkMetadata {
  imageUrl: string | null;
  title: string | null;
  priceText: string | null;
  resolvedUrl: string;
}

function decodeHtmlEntities(text: string): string {
  return text
    .replace(/&amp;/gi, '&')
    .replace(/&quot;/gi, '"')
    .replace(/&#39;|&apos;/gi, "'")
    .replace(/&lt;/gi, '<')
    .replace(/&gt;/gi, '>')
    .replace(/&#x27;/gi, "'")
    .replace(/&#(\d+);/g, (_m, code) => {
      const n = Number(code);
      return Number.isFinite(n) ? String.fromCharCode(n) : '';
    })
    .trim();
}

function sanitizeImageUrl(raw: string | null | undefined, baseUrl: string): string | null {
  if (!raw) return null;
  let cleaned = decodeHtmlEntities(raw).replace(/\\u002F/gi, '/').replace(/\\\//g, '/').trim();
  if (!cleaned) return null;

  if (cleaned.startsWith('//')) {
    cleaned = `https:${cleaned}`;
  } else if (cleaned.startsWith('/')) {
    const originMatch = baseUrl.match(/^(https?:\/\/[^/]+)/i);
    if (originMatch) {
      cleaned = `${originMatch[1]}${cleaned}`;
    }
  } else if (cleaned.startsWith('http://')) {
    cleaned = `https://${cleaned.slice('http://'.length)}`;
  }

  if (!/^https?:\/\/.+/i.test(cleaned)) {
    return null;
  }
  // Reject obvious non-product logos/favicons/tracking pixels
  if (/\b(favicon|sprite|pixel|analytics|logo-small)\b/i.test(cleaned) || cleaned.endsWith('.svg')) {
    return null;
  }
  return cleaned;
}

function matchMetaContent(html: string, keys: string[]): string | null {
  for (const key of keys) {
    const escaped = key.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
    // Match <meta property="og:image" content="..."> OR <meta content="..." property="og:image">
    const p1 = new RegExp(
      `<meta[^>]+(?:property|name|itemprop)=["']${escaped}["'][^>]+content=["']([^"']+)["']`,
      'i'
    );
    const m1 = html.match(p1);
    if (m1 && m1[1]) return m1[1];

    const p2 = new RegExp(
      `<meta[^>]+content=["']([^"']+)["'][^>]+(?:property|name|itemprop)=["']${escaped}["']`,
      'i'
    );
    const m2 = html.match(p2);
    if (m2 && m2[1]) return m2[1];
  }
  return null;
}

function extractFromJsonLdOrState(html: string, baseUrl: string): {
  imageUrl: string | null;
  title: string | null;
  priceText: string | null;
} {
  let imageUrl: string | null = null;
  let title: string | null = null;
  let priceText: string | null = null;

  // 1. Check JSON-LD blocks for Product schema
  const scriptRegex = /<script[^>]+type=["']application\/ld\+json["'][^>]*>([\s\S]*?)<\/script>/gi;
  let match: RegExpExecArray | null;
  while ((match = scriptRegex.exec(html)) !== null) {
    const rawJson = match[1]?.trim();
    if (!rawJson) continue;
    try {
      const parsed = JSON.parse(rawJson);
      const candidates = Array.isArray(parsed)
        ? parsed
        : parsed && Array.isArray(parsed['@graph'])
        ? parsed['@graph']
        : [parsed];

      for (const item of candidates) {
        if (!item || typeof item !== 'object') continue;
        if (!title && typeof item.name === 'string' && item.name.trim().length > 2) {
          title = decodeHtmlEntities(item.name);
        }
        if (!imageUrl && item.image) {
          const rawImg = Array.isArray(item.image)
            ? typeof item.image[0] === 'string'
              ? item.image[0]
              : item.image[0]?.url || item.image[0]?.contentUrl
            : typeof item.image === 'string'
            ? item.image
            : item.image?.url || item.image?.contentUrl;
          imageUrl = sanitizeImageUrl(rawImg, baseUrl);
        }
        if (!priceText && item.offers) {
          const offer = Array.isArray(item.offers) ? item.offers[0] : item.offers;
          if (offer && (offer.price || offer.lowPrice)) {
            const p = offer.price || offer.lowPrice;
            const curr = offer.priceCurrency === 'TRY' || !offer.priceCurrency ? 'TL' : offer.priceCurrency;
            priceText = `${p} ${curr}`;
          }
        }
      }
    } catch {
      // Ignore malformed JSON-LD block and continue
    }
  }

  // 2. Fallback regex for common Turkish marketplace CDN product images (Trendyol dsmcdn, Hepsiburada, Zara, Mango, Mavi, Boyner)
  if (!imageUrl) {
    const cdnPatterns = [
      /https?:\/\/cdn\.dsmcdn\.com\/[^"'\s\\<>]+?\.(?:jpg|jpeg|png|webp)/i,
      /https?:\/\/productimages\.hepsiburada\.net\/[^"'\s\\<>]+?\.(?:jpg|jpeg|png|webp)/i,
      /https?:\/\/static\.zara\.net\/photos\/[^"'\s\\<>]+?\.(?:jpg|jpeg|png|webp)/i,
      /https?:\/\/st\.mngbcn\.com\/rcs\/pics\/static\/[^"'\s\\<>]+?\.(?:jpg|jpeg|png|webp)/i,
      /https?:\/\/sky-static\.mavi\.com\/[^"'\s\\<>]+?\.(?:jpg|jpeg|png|webp)/i,
      /https?:\/\/statics\.boyner\.com\.tr\/[^"'\s\\<>]+?\.(?:jpg|jpeg|png|webp)/i,
    ];
    for (const pat of cdnPatterns) {
      const m = html.match(pat);
      if (m && m[0]) {
        imageUrl = sanitizeImageUrl(m[0], baseUrl);
        if (imageUrl) break;
      }
    }
  }

  return { imageUrl, title, priceText };
}

export function parseProductHtmlMetadata(
  html: string,
  resolvedUrl: string
): ExtractedLinkMetadata {
  const ogImage = sanitizeImageUrl(
    matchMetaContent(html, [
      'og:image:secure_url',
      'og:image',
      'twitter:image:src',
      'twitter:image',
      'image',
    ]),
    resolvedUrl
  );

  const rawOgTitle = matchMetaContent(html, ['og:title', 'twitter:title']);
  let cleanTitle = rawOgTitle ? decodeHtmlEntities(rawOgTitle) : null;

  if (!cleanTitle) {
    const titleTag = html.match(/<title[^>]*>([^<]+)<\/title>/i);
    if (titleTag && titleTag[1]) {
      cleanTitle = decodeHtmlEntities(titleTag[1]);
    }
  }

  // Strip noisy marketplace suffixes from title (e.g. " - Trendyol", " Fiyatı, Yorumları")
  if (cleanTitle) {
    cleanTitle = cleanTitle
      .replace(/\s*[-|]\s*(Trendyol|Hepsiburada|ZARA|Zara|Mango|Boyner|Mavi|Koton|LC Waikiki|DeFacto).*$/i, '')
      .replace(/\s*Fiyatı,?\s*Yorumları.*$/i, '')
      .replace(/\s*Fiyatları ve Özellikleri.*$/i, '')
      .trim();
  }

  const ld = extractFromJsonLdOrState(html, resolvedUrl);

  const metaPrice = matchMetaContent(html, [
    'product:price:amount',
    'og:price:amount',
  ]);
  const priceText =
    ld.priceText || (metaPrice ? `${decodeHtmlEntities(metaPrice)} TL` : null);

  return {
    imageUrl: ogImage || ld.imageUrl || null,
    title: cleanTitle || ld.title || null,
    priceText,
    resolvedUrl,
  };
}

/**
 * Single user-initiated fetch to extract the exact product image & title
 * from the pasted marketplace URL (supports short links like ty.gl via redirect).
 */
export async function fetchProductLinkMetadata(
  rawUrl: string
): Promise<ExtractedLinkMetadata | null> {
  const normalized = normalizeProductUrl(rawUrl);
  if (!normalized) return null;

  // If the user pasted a direct image URL (.jpg/.png/.webp), use it as-is!
  if (/\.(jpg|jpeg|png|webp)(\?.*)?$/i.test(normalized)) {
    return {
      imageUrl: normalized,
      title: null,
      priceText: null,
      resolvedUrl: normalized,
    };
  }

  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 4500);

  try {
    const response = await fetch(normalized, {
      method: 'GET',
      headers: {
        Accept: 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
        'Accept-Language': 'tr-TR,tr;q=0.9,en-US;q=0.7,en;q=0.5',
        'User-Agent':
          'Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Mobile Safari/537.36',
      },
      signal: controller.signal,
    });
    clearTimeout(timer);

    const finalUrl = response.url || normalized;
    if (!response.ok) {
      return {
        imageUrl: null,
        title: null,
        priceText: null,
        resolvedUrl: finalUrl,
      };
    }

    const html = await response.text();
    return parseProductHtmlMetadata(html, finalUrl);
  } catch {
    clearTimeout(timer);
    return null;
  }
}
