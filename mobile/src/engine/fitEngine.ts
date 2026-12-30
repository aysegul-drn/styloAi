import { INITIAL_PRODUCTS } from '../data/products';
import { BodyProfile, GarmentShape, Product, SizeKey, WardrobeCategory } from '../types/stylo';

export function getAdjustedScore(product: Product, sizeKey: SizeKey, profile: BodyProfile): number {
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

export function getRecommendedSizeForProfile(product: Product, profile: BodyProfile): SizeKey {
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

function detectMarketplace(url: string): string {
  const lower = url.toLowerCase();
  if (lower.includes('trendyol')) return 'Trendyol';
  if (lower.includes('hepsiburada')) return 'Hepsiburada';
  if (lower.includes('zara')) return 'Zara';
  if (lower.includes('mango')) return 'Mango';
  if (lower.includes('boyner')) return 'Boyner';
  if (lower.includes('mavi')) return 'Mavi';
  if (lower.includes('lcw') || lower.includes('lcwaikiki')) return 'LC Waikiki';
  return 'Pazaryeri';
}

function slugToTitle(slug: string): string {
  const cleaned = slug
    .replace(/https?:\/\/[^/]+\//i, '')
    .replace(/\?.*$/, '')
    .replace(/-p-\d+.*$/i, '')
    .replace(/\.(html|htm|php)$/i, '')
    .split('/')
    .filter(Boolean)
    .pop();

  if (!cleaned) return 'Analiz Edilen Pazaryeri Ürünü';

  const words = cleaned
    .split(/[-_]+/)
    .filter((w) => w.length > 1 && !/^\d+$/.test(w))
    .slice(0, 5)
    .map((w) => w.charAt(0).toUpperCase() + w.slice(1).toLowerCase());

  return words.length > 0 ? words.join(' ') : 'Seçili Pazaryeri Parçası';
}

export function resolveProductFromInput(
  rawUrl: string,
  existingProducts: Product[],
  screenshotUri?: string
): Product {
  const trimmed = rawUrl.trim();
  const lower = trimmed.toLowerCase();

  // Check if URL matches an existing product directly
  if (trimmed) {
    const exactMatch = existingProducts.find(
      (p) =>
        (p.sourceUrl && p.sourceUrl.toLowerCase() === lower) ||
        lower.includes(p.id)
    );
    if (exactMatch) {
      return screenshotUri ? { ...exactMatch, screenshotUri } : exactMatch;
    }
  }

  if (!trimmed && !screenshotUri) {
    return existingProducts[0];
  }

  // Infer garment category & shape deterministically from URL keywords
  let shape: GarmentShape = 'blazer';
  let category: Exclude<WardrobeCategory, 'Tümü'> = 'Üst Giyim';
  let template = INITIAL_PRODUCTS[3]; // blazer fallback

  if (/(elbise|dress|etek|tulum)/i.test(lower)) {
    shape = 'dress';
    category = 'Elbise';
    template = INITIAL_PRODUCTS[0];
  } else if (/(kaban|mont|trenckot|palto|pardosu|coat)/i.test(lower)) {
    shape = 'coat';
    category = 'Dış Giyim';
    template = INITIAL_PRODUCTS[1];
  } else if (/(jean|pantolon|denim|sort|tayt)/i.test(lower)) {
    shape = 'jeans';
    category = 'Alt Giyim';
    template = INITIAL_PRODUCTS[2];
  } else if (/(ceket|blazer|gomlek|kazak|triko|tisort|bluz)/i.test(lower)) {
    shape = 'blazer';
    category = 'Üst Giyim';
    template = INITIAL_PRODUCTS[3];
  } else if (screenshotUri && !trimmed) {
    // Screenshot-only analysis defaults to current template or smart dress entry
    return {
      ...INITIAL_PRODUCTS[0],
      id: `ekran-${Date.now()}`,
      name: 'Ekran Görüntüsü Ürünü',
      screenshotUri,
    };
  }

  const marketplace = detectMarketplace(trimmed);
  const title = slugToTitle(trimmed);
  const id = `custom-${title.toLowerCase().replace(/[^a-z0-9]+/g, '-')}-${Date.now().toString().slice(-4)}`;

  return {
    ...template,
    id,
    name: title,
    marketplace,
    category,
    shape,
    sourceUrl: trimmed || undefined,
    screenshotUri,
  };
}
