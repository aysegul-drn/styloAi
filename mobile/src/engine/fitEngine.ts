import { INITIAL_PRODUCTS } from '../data/products';
import {
  BodyProfile,
  GarmentShape,
  Product,
  SizeKey,
  WardrobeCategory,
} from '../types/stylo';

export type SelectableCategory = Exclude<WardrobeCategory, 'Tümü'>;

export function getAdjustedScore(
  product: Product,
  sizeKey: SizeKey,
  profile: BodyProfile
): number {
  let base = product.sizes[sizeKey].score;

  if (profile.fitPref === 'Rahat' && sizeKey === 'L') {
    base = Math.min(98, base + 5);
  }
  if (profile.fitPref === 'Dar' && sizeKey === 'S') {
    base = Math.min(98, base + 5);
  }
  if (profile.waist > 78 && sizeKey === 'S') {
    base = Math.max(55, base - 6);
  }
  if (profile.waist > 78 && sizeKey === 'L') {
    base = Math.min(97, base + 4);
  }
  if (profile.chest > 96 && sizeKey === 'S') {
    base = Math.max(52, base - 5);
  }
  if (profile.chest > 96 && sizeKey === 'L') {
    base = Math.min(97, base + 4);
  }
  if (profile.waist < 66 && sizeKey === 'S') {
    base = Math.min(97, base + 4);
  }
  if (profile.waist < 66 && sizeKey === 'L') {
    base = Math.max(55, base - 5);
  }

  return Math.round(base);
}

export function getRecommendedSizeForProfile(
  product: Product,
  profile: BodyProfile
): SizeKey {
  const sizes: SizeKey[] = ['S', 'M', 'L'];
  let best: SizeKey = product.recommendedSize;
  let bestScore = -1;

  for (const sz of sizes) {
    const sc = getAdjustedScore(product, sz, profile);
    if (sc > bestScore) {
      bestScore = sc;
      best = sz;
    }
  }
  return best;
}

/**
 * Normalizes Turkish characters and URL-encoded strings to lowercase ASCII
 * for reliable keyword matching across marketplace links.
 */
export function normalizeForMatching(input: string): string {
  let decoded = input;
  try {
    decoded = decodeURIComponent(input);
  } catch {
    // Keep raw string if malformed URI encoding
  }
  return decoded
    .toLowerCase()
    .replace(/ı/g, 'i')
    .replace(/İ/g, 'i')
    .replace(/ş/g, 's')
    .replace(/ğ/g, 'g')
    .replace(/ü/g, 'u')
    .replace(/ö/g, 'o')
    .replace(/ç/g, 'c');
}

export function isValidProductUrl(rawUrl: string): boolean {
  const trimmed = rawUrl.trim();
  if (!trimmed) return false;

  const withScheme = /^https?:\/\//i.test(trimmed)
    ? trimmed
    : `https://${trimmed}`;

  // Reject plain words without a domain dot or spaces
  if (/\s/.test(trimmed)) return false;
  return /^https?:\/\/[a-z0-9-]+(\.[a-z0-9-]+)+(\/.*)?$/i.test(withScheme);
}

export function normalizeProductUrl(rawUrl: string): string {
  const trimmed = rawUrl.trim();
  if (!trimmed) return '';
  return /^https?:\/\//i.test(trimmed) ? trimmed : `https://${trimmed}`;
}

export function detectMarketplace(url: string): string {
  const lower = normalizeForMatching(url);
  if (lower.includes('trendyol') || lower.includes('ty.gl')) return 'Trendyol';
  if (lower.includes('hepsiburada') || lower.includes('hb.biz')) return 'Hepsiburada';
  if (lower.includes('zara')) return 'Zara';
  if (lower.includes('mango')) return 'Mango';
  if (lower.includes('bershka')) return 'Bershka';
  if (lower.includes('stradivarius')) return 'Stradivarius';
  if (lower.includes('pullandbear')) return 'Pull&Bear';
  if (lower.includes('boyner')) return 'Boyner';
  if (lower.includes('mavi')) return 'Mavi';
  if (lower.includes('koton')) return 'Koton';
  if (lower.includes('defacto')) return 'DeFacto';
  if (lower.includes('lcw') || lower.includes('lcwaikiki')) return 'LC Waikiki';
  if (lower.includes('n11')) return 'n11';
  if (lower.includes('amazon')) return 'Amazon';
  if (lower.includes('hm.com')) return 'H&M';
  return 'Pazaryeri';
}

function extractSlugSegment(url: string): string {
  let decoded = url;
  try {
    decoded = decodeURIComponent(url);
  } catch {
    // keep raw
  }

  const cleanedPath = decoded
    .replace(/^https?:\/\/[^/]+\/?/i, '')
    .replace(/[?#].*$/, '')
    .replace(/-p-\d+.*$/i, '')
    .replace(/\.(html|htm|php)$/i, '');

  const segments = cleanedPath.split('/').filter(Boolean);
  if (segments.length === 0) return '';

  // Pick the most descriptive path segment (avoid generic IDs or 'tr' / 'urun')
  const candidates = segments.filter(
    (seg) =>
      seg.length > 2 &&
      !/^\d+$/.test(seg) &&
      !/^(tr|en|p|c|sr|urun|product|detay|kadin|erkek|giyim)$/i.test(seg)
  );
  return candidates.length > 0 ? candidates[candidates.length - 1] : segments[segments.length - 1];
}

function slugToTitle(url: string, categoryHint?: SelectableCategory): string {
  const segment = extractSlugSegment(url);
  if (!segment) {
    if (categoryHint === 'Alt Giyim') return 'Pazaryeri Pantolon / Alt Giyim';
    if (categoryHint === 'Dış Giyim') return 'Pazaryeri Dış Giyim Ürünü';
    if (categoryHint === 'Elbise') return 'Pazaryeri Elbise';
    if (categoryHint === 'Üst Giyim') return 'Pazaryeri Üst Giyim Ürünü';
    return 'Analiz Edilen Pazaryeri Ürünü';
  }

  const words = segment
    .split(/[-_]+/)
    .filter((w) => w.length > 1 && !/^\d+$/.test(w))
    .slice(0, 6)
    .map((w) => w.charAt(0).toUpperCase() + w.slice(1).toLowerCase());

  return words.length > 0 ? words.join(' ') : 'Seçili Pazaryeri Parçası';
}

export function detectColorFromText(normalized: string): {
  colorHex: string;
  accentHex: string;
} | null {
  if (/\b(siyah|black|antrasit)\b/.test(normalized)) {
    return { colorHex: '#252927', accentHex: '#E3E6E4' };
  }
  if (/\b(beyaz|ekru|krem|ivory|white)\b/.test(normalized)) {
    return { colorHex: '#E7E2D8', accentHex: '#F7F4EE' };
  }
  if (/\b(bej|tas|kum|vizon|camel|beige|khaki|haki)\b/.test(normalized)) {
    return { colorHex: '#9C8265', accentHex: '#EDE4D7' };
  }
  if (/\b(kahve|taba|chocolate|brown)\b/.test(normalized)) {
    return { colorHex: '#6F4E37', accentHex: '#EDE0D4' };
  }
  if (/\b(lacivert|navy)\b/.test(normalized)) {
    return { colorHex: '#1F3047', accentHex: '#DCE3EC' };
  }
  if (/\b(mavi|denim|indigo|blue)\b/.test(normalized)) {
    return { colorHex: '#3A5A78', accentHex: '#DCE8F2' };
  }
  if (/\b(yesil|zeytin|haki|green|mint|ada)\b/.test(normalized)) {
    return { colorHex: '#2D6A4F', accentHex: '#D8F3DC' };
  }
  if (/\b(gri|melanj|grey|gray)\b/.test(normalized)) {
    return { colorHex: '#6B7270', accentHex: '#E4E7E6' };
  }
  if (/\b(bordo|kirmizi|burgundy|red)\b/.test(normalized)) {
    return { colorHex: '#7A2E34', accentHex: '#F2E0E2' };
  }
  if (/\b(pembe|pudra|pink|fusya)\b/.test(normalized)) {
    return { colorHex: '#C27E91', accentHex: '#F7E6EB' };
  }
  return null;
}

export function categoryToTemplate(category: SelectableCategory): {
  shape: GarmentShape;
  template: Product;
} {
  switch (category) {
    case 'Elbise':
      return { shape: 'dress', template: INITIAL_PRODUCTS[0] };
    case 'Dış Giyim':
      return { shape: 'coat', template: INITIAL_PRODUCTS[1] };
    case 'Alt Giyim':
      return { shape: 'jeans', template: INITIAL_PRODUCTS[2] };
    case 'Üst Giyim':
    default:
      return { shape: 'blazer', template: INITIAL_PRODUCTS[3] };
  }
}

export function detectCategoryFromText(text: string): SelectableCategory | null {
  const norm = normalizeForMatching(text);
  // Check slug tokens with separators replaced by spaces for exact word matching
  const tokenized = ` ${norm.replace(/[^a-z0-9]+/g, ' ')} `;

  // 1. Alt Giyim (check first so e.g. "kumas-pantolon", "ceket-boyu-etek", "yuksek-bel-jean" never fall into jacket!)
  if (
    /\b(pantolon|pant|pants|trouser|trousers|jean|jeans|denim|kot|momjean|esofman|jogger|joggers|kargo|cargo|palazzo|culotte|chino|chinos|tayt|legging|leggings|sort|shorts|capri|kapri|salopet|paca|havuc|flare|straight|skinny|baggy|wide\s*leg|kumas\s*pantolon)\b/.test(
      tokenized
    )
  ) {
    return 'Alt Giyim';
  }

  // 2. Elbise
  if (
    /\b(elbise|dress|dresses|tulum|jumpsuit|abiye|kaftan|midi\s*elbise|maxi\s*elbise|mini\s*elbise)\b/.test(
      tokenized
    )
  ) {
    return 'Elbise';
  }

  // 3. Dış Giyim
  if (
    /\b(kaban|mont|trenckot|trench|palto|pardosu|coat|parka|yagmurluk|sismemont|sisme|puffer|yelek|vest|panço|panco|kurk|pelus)\b/.test(
      tokenized
    )
  ) {
    return 'Dış Giyim';
  }

  // 4. Üst Giyim
  if (
    /\b(ceket|blazer|gomlek|shirt|bluz|blouse|kazak|sweater|triko|knit|tisort|tshirt|t\s*shirt|sweatshirt|hoodie|hirka|cardigan|atlet|bustiyer|crop|tunik|polo|suveter|bodysuit|top)\b/.test(
      tokenized
    )
  ) {
    return 'Üst Giyim';
  }

  return null;
}

export function recategorizeProduct(
  product: Product,
  nextCategory: SelectableCategory
): Product {
  const { shape, template } = categoryToTemplate(nextCategory);
  return {
    ...product,
    category: nextCategory,
    shape,
    fitType: template.fitType,
    stretch: template.stretch,
    fabric: template.fabric,
    warnings: template.warnings,
    sizes: template.sizes,
    complements: template.complements,
    combinability: template.combinability,
    recommendedSize: template.recommendedSize,
  };
}

export interface ExternalProductMeta {
  imageUrl?: string | null;
  title?: string | null;
  priceText?: string | null;
  resolvedUrl?: string | null;
}

export function resolveProductFromInput(
  rawUrl: string,
  existingProducts: Product[],
  screenshotUri?: string,
  overrideCategory?: SelectableCategory | null,
  customTitle?: string,
  externalMeta?: ExternalProductMeta | null
): Product {
  const trimmed = rawUrl.trim();
  const effectiveUrl =
    externalMeta?.resolvedUrl && externalMeta.resolvedUrl.trim().length > 0
      ? externalMeta.resolvedUrl.trim()
      : trimmed;
  const normalizedUrl = effectiveUrl ? normalizeProductUrl(effectiveUrl) : '';
  const lowerUrl = normalizedUrl.toLowerCase();

  const resolvedImageUri =
    screenshotUri || externalMeta?.imageUrl || undefined;

  // Exact match against already-known products (only when user hasn't forced a different category or custom image)
  if (trimmed && !overrideCategory && !resolvedImageUri) {
    const rawNormalized = normalizeProductUrl(trimmed).toLowerCase();
    const exactMatch = existingProducts.find(
      (p) =>
        p.sourceUrl &&
        (normalizeProductUrl(p.sourceUrl).toLowerCase() === lowerUrl ||
          normalizeProductUrl(p.sourceUrl).toLowerCase() === rawNormalized)
    );
    if (exactMatch) {
      return exactMatch;
    }
  }

  const slugText = normalizedUrl ? extractSlugSegment(normalizedUrl) : '';
  const metaTitle = externalMeta?.title?.trim() || '';
  const combinedForDetection = `${customTitle || ''} ${metaTitle} ${slugText} ${normalizedUrl}`;
  const detectedCategory =
    overrideCategory || detectCategoryFromText(combinedForDetection) || 'Üst Giyim';

  const { shape, template } = categoryToTemplate(detectedCategory);
  const marketplace = normalizedUrl
    ? detectMarketplace(normalizedUrl)
    : 'Ekran Görüntüsü';
  const title =
    customTitle && customTitle.trim().length > 0
      ? customTitle.trim()
      : metaTitle.length > 2
      ? metaTitle
      : normalizedUrl
      ? slugToTitle(normalizedUrl, detectedCategory)
      : `Ekran Görüntüsü · ${detectedCategory}`;

  const colorMatch = detectColorFromText(
    normalizeForMatching(`${customTitle || ''} ${metaTitle} ${slugText}`)
  );

  const safeIdBase = title
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, '-')
    .replace(/^-|-$/g, '')
    .slice(0, 28);

  return {
    ...template,
    id: `custom-${safeIdBase || 'urun'}-${Date.now().toString().slice(-4)}`,
    name: title,
    marketplace,
    category: detectedCategory,
    shape,
    colorHex: colorMatch ? colorMatch.colorHex : template.colorHex,
    accentHex: colorMatch ? colorMatch.accentHex : template.accentHex,
    sourceUrl: normalizedUrl || undefined,
    screenshotUri,
    imageUri: resolvedImageUri,
    price:
      externalMeta?.priceText ||
      (normalizedUrl ? 'Pazaryerinde Güncel' : 'Kullanıcı Yüklemesi'),
  };
}
