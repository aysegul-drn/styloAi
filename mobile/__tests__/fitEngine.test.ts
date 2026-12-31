import { INITIAL_PRODUCTS } from '../src/data/products';
import { getOutfitLookForProduct, getOutfitPoolSize } from '../src/data/outfitCatalog';
import { parseGradioSseCompleteData } from '../src/services/aiVtonService';
import { parseProductHtmlMetadata } from '../src/services/productLinkExtractor';
import {
  detectCategoryFromText,
  getAdjustedScore,
  getRecommendedSizeForProfile,
  isValidProductUrl,
  recategorizeProduct,
  resolveProductFromInput,
} from '../src/engine/fitEngine';
import { BodyProfile } from '../src/types/stylo';

const baseProfile: BodyProfile = {
  height: 168,
  chest: 90,
  waist: 72,
  hip: 98,
  shoulder: 40,
  fitPref: 'Normal',
};

describe('StyloAI Deterministic Fit Engine', () => {
  it('returns exact prototype score for Keten Midi Elbise M size under default profile', () => {
    const dress = INITIAL_PRODUCTS[0];
    expect(getAdjustedScore(dress, 'M', baseProfile)).toBe(92);
    expect(getRecommendedSizeForProfile(dress, baseProfile)).toBe('M');
  });

  it('recommends S size for Oversize Kase Kaban', () => {
    const coat = INITIAL_PRODUCTS[1];
    expect(getAdjustedScore(coat, 'S', baseProfile)).toBe(94);
    expect(getRecommendedSizeForProfile(coat, baseProfile)).toBe('S');
  });

  it('boosts L size score when user prefers Rahat fit and higher waist measurement', () => {
    const dress = INITIAL_PRODUCTS[0];
    const relaxedProfile: BodyProfile = {
      ...baseProfile,
      waist: 84,
      fitPref: 'Rahat',
    };
    const scoreS = getAdjustedScore(dress, 'S', relaxedProfile);
    const scoreL = getAdjustedScore(dress, 'L', relaxedProfile);
    expect(scoreS).toBe(70);
    expect(scoreL).toBe(90);
  });

  it('resolves custom marketplace product URLs deterministically', () => {
    const custom = resolveProductFromInput(
      'https://www.zara.com/tr/keten-karisimli-ceket-p-51230',
      INITIAL_PRODUCTS
    );
    expect(custom.marketplace).toBe('Zara');
    expect(custom.category).toBe('Üst Giyim');
    expect(custom.shape).toBe('blazer');
    expect(custom.name).toContain('Keten');
  });

  it('classifies Turkish and English pants URLs as Alt Giyim, never blazer', () => {
    const urls = [
      'https://www.trendyol.com/kadin-siyah-kumas-pantolon-p-12345',
      'https://www.zara.com/tr/wide-leg-trousers-p-888',
      'https://www.mavi.com/kargo-pantolon-p-444',
      'https://www.hepsiburada.com/yuksek-bel-kot-palazzo-esofman',
      'www.mango.com/tr/siyah-pantolon',
    ];
    for (const url of urls) {
      const resolved = resolveProductFromInput(url, INITIAL_PRODUCTS);
      expect(resolved.category).toBe('Alt Giyim');
      expect(resolved.shape).toBe('jeans');
    }
    const blackPants = resolveProductFromInput(urls[0], INITIAL_PRODUCTS);
    expect(blackPants.colorHex).toBe('#252927');
  });

  it('validates product URLs and rejects empty or plain-text inputs', () => {
    expect(isValidProductUrl('')).toBe(false);
    expect(isValidProductUrl('   ')).toBe(false);
    expect(isValidProductUrl('pantolon')).toBe(false);
    expect(isValidProductUrl('www.trendyol.com/kadin-pantolon-p-12')).toBe(true);
    expect(isValidProductUrl('https://ty.gl/abc123')).toBe(true);
  });

  it('supports manual category override and recategorization', () => {
    expect(detectCategoryFromText('ceket yaka palazzo pantolon')).toBe('Alt Giyim');
    const shortLink = resolveProductFromInput(
      'https://ty.gl/xyz789',
      INITIAL_PRODUCTS,
      undefined,
      'Alt Giyim',
      'Siyah Bol Paça Pantolon'
    );
    expect(shortLink.marketplace).toBe('Trendyol');
    expect(shortLink.category).toBe('Alt Giyim');
    expect(shortLink.shape).toBe('jeans');
    expect(shortLink.name).toBe('Siyah Bol Paça Pantolon');

    const switched = recategorizeProduct(shortLink, 'Dış Giyim');
    expect(switched.category).toBe('Dış Giyim');
    expect(switched.shape).toBe('coat');
  });

  it('cycles varied outfit recommendations with zero Pinterest URLs', () => {
    const pants = resolveProductFromInput(
      'https://www.trendyol.com/kadin-siyah-kumas-pantolon-p-12345',
      INITIAL_PRODUCTS
    );
    const poolSize = getOutfitPoolSize('Alt Giyim');
    expect(poolSize).toBeGreaterThanOrEqual(3);

    const look0 = getOutfitLookForProduct(pants, 0);
    const look1 = getOutfitLookForProduct(pants, 1);
    expect(look0.styleName).not.toBe(look1.styleName);
    expect(look0.items[0].name).not.toBe(look1.items[0].name);

    for (let i = 0; i < poolSize; i++) {
      const look = getOutfitLookForProduct(pants, i);
      expect(look.items).toHaveLength(3);
      for (const item of look.items) {
        expect((item.url || '').toLowerCase()).not.toContain('pinterest');
      }
    }
  });

  it('extracts exact product image and title from marketplace HTML and preserves imageUri untouched', () => {
    const sampleHtml = `
      <html>
        <head>
          <meta property="og:title" content="Mavi Kadın Yüksek Bel Palazzo Pantolon - Trendyol" />
          <meta property="og:image" content="https://cdn.dsmcdn.com/ty1200/product/media/images/palazzo-pantolon.jpg" />
          <meta property="product:price:amount" content="1199" />
        </head>
      </html>
    `;
    const meta = parseProductHtmlMetadata(
      sampleHtml,
      'https://www.trendyol.com/mavi/palazzo-pantolon-p-998877'
    );
    expect(meta.imageUrl).toBe(
      'https://cdn.dsmcdn.com/ty1200/product/media/images/palazzo-pantolon.jpg'
    );
    expect(meta.title).toBe('Mavi Kadın Yüksek Bel Palazzo Pantolon');
    expect(meta.priceText).toBe('1199 TL');

    const resolvedFromLink = resolveProductFromInput(
      'https://ty.gl/shortlink123',
      INITIAL_PRODUCTS,
      undefined,
      null,
      '',
      meta
    );
    expect(resolvedFromLink.imageUri).toBe(meta.imageUrl);
    expect(resolvedFromLink.category).toBe('Alt Giyim');
    expect(resolvedFromLink.marketplace).toBe('Trendyol');

    // User-uploaded photo takes top priority and is kept verbatim
    const userUploadUri = 'file:///data/user/0/com.styloai.app/cache/my_garment.jpg';
    const resolvedFromUpload = resolveProductFromInput(
      'https://ty.gl/shortlink123',
      INITIAL_PRODUCTS,
      userUploadUri,
      null,
      '',
      meta
    );
    expect(resolvedFromUpload.screenshotUri).toBe(userUploadUri);
    expect(resolvedFromUpload.imageUri).toBe(userUploadUri);
  });

  it('parses Gradio VTON SSE complete and Gallery responses accurately', () => {
    const leffaSse = [
      'event: heartbeat',
      'data: null',
      'event: complete',
      'data: [{"path": "/tmp/gradio/abc/out.webp", "url": "https://franciszzj-leffa.hf.space/gradio_api/file=/tmp/gradio/abc/out.webp"}, null, null]',
    ].join('\n');

    expect(
      parseGradioSseCompleteData(
        leffaSse,
        'https://franciszzj-leffa.hf.space',
        '/gradio_api'
      )
    ).toBe('https://franciszzj-leffa.hf.space/gradio_api/file=/tmp/gradio/abc/out.webp');

    const ootdGallerySse = [
      'event: complete',
      'data: [[{"image": {"path": "/tmp/gradio/xyz/res.png"}}]]',
    ].join('\n');

    expect(
      parseGradioSseCompleteData(
        ootdGallerySse,
        'https://levihsu-ootdiffusion.hf.space',
        '/gradio_api'
      )
    ).toBe('https://levihsu-ootdiffusion.hf.space/gradio_api/file=/tmp/gradio/xyz/res.png');
  });
});
