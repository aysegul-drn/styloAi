import { ComplementItem, Product, WardrobeCategory } from '../types/stylo';

export interface OutfitLook {
  styleName: string;
  moodTag: string;
  items: ComplementItem[];
}

type CategoryKey = Exclude<WardrobeCategory, 'Tümü'>;

/**
 * Curated editorial outfit looks inspired by minimalist, Parisian, old-money,
 * and street-style aesthetics. Zero external inspiration-board URLs — all
 * shopping links point strictly to Trendyol / Hepsiburada search pages.
 */
const OUTFIT_POOL: Record<CategoryKey, OutfitLook[]> = {
  'Alt Giyim': [
    {
      styleName: 'Old Money / Klasik',
      moodTag: 'Minimalist & Zarif',
      items: [
        {
          name: 'Ekru Poplin Oversize Gömlek',
          store: 'Trendyol',
          price: '849 TL',
          hsl: 'Kontrast Denge (HSL 97%)',
          swatch: '#F5EFE6',
          url: 'https://www.trendyol.com/sr?q=ekru+poplin+oversize+gomlek',
        },
        {
          name: 'Siyah Deri Gold Tokalı Loafer',
          store: 'Hepsiburada',
          price: '1.790 TL',
          hsl: 'Klasik Vurgu (HSL 95%)',
          swatch: '#252927',
          url: 'https://www.hepsiburada.com/ara?q=siyah+deri+tokali+loafer',
        },
        {
          name: 'Kahverengi İnce Deri Kemer',
          store: 'Trendyol',
          price: '360 TL',
          hsl: 'Sıcak Denge (HSL 93%)',
          swatch: '#6F4E37',
          url: 'https://www.trendyol.com/sr?q=kahverengi+ince+deri+kemer',
        },
      ],
    },
    {
      styleName: 'Parisian Chic',
      moodTag: 'Gündüzden Akşama',
      items: [
        {
          name: 'Bordo İnce Triko Kazak',
          store: 'Trendyol',
          price: '760 TL',
          hsl: 'Sıcak Kontrast (HSL 94%)',
          swatch: '#7A2E34',
          url: 'https://www.trendyol.com/sr?q=bordo+ince+triko+kazak',
        },
        {
          name: 'Taba Süet Omuz Çantası',
          store: 'Hepsiburada',
          price: '980 TL',
          hsl: 'Toprak Uyumu (HSL 93%)',
          swatch: '#8D5B4C',
          url: 'https://www.hepsiburada.com/ara?q=taba+suet+omuz+cantasi',
        },
        {
          name: 'Siyah Sivri Burun Babet',
          store: 'Trendyol',
          price: '1.150 TL',
          hsl: 'Zarif Form (HSL 95%)',
          swatch: '#252927',
          url: 'https://www.trendyol.com/sr?q=siyah+sivri+burun+babet',
        },
      ],
    },
    {
      styleName: 'Clean Girl / Minimal',
      moodTag: 'Rahat & Modern',
      items: [
        {
          name: 'Krem Ribanalı Basic Atlet',
          store: 'Trendyol',
          price: '320 TL',
          hsl: 'Yumuşak Nötr (HSL 98%)',
          swatch: '#EDE7DC',
          url: 'https://www.trendyol.com/sr?q=krem+ribanali+basic+atlet',
        },
        {
          name: 'Beyaz Minimal Deri Sneaker',
          store: 'Hepsiburada',
          price: '1.450 TL',
          hsl: 'Ferahlık (HSL 96%)',
          swatch: '#FAF9F6',
          url: 'https://www.hepsiburada.com/ara?q=beyaz+minimal+deri+sneaker',
        },
        {
          name: 'Minimal Altın Kelepçe Bileklik',
          store: 'Trendyol',
          price: '290 TL',
          hsl: 'Parlak Vurgu (HSL 92%)',
          swatch: '#D4AF37',
          url: 'https://www.trendyol.com/sr?q=minimal+altin+kelepce+bileklik',
        },
      ],
    },
    {
      styleName: 'Ofis / Akıllı Şık',
      moodTag: 'Şehirli & Net',
      items: [
        {
          name: 'Taş Rengi Kruvaze Blazer',
          store: 'Trendyol',
          price: '1.890 TL',
          hsl: 'Nötr Katman (HSL 95%)',
          swatch: '#A89885',
          url: 'https://www.trendyol.com/sr?q=tas+rengi+kruvaze+blazer',
        },
        {
          name: 'Altın Halka Küpe & Saat Seti',
          store: 'Hepsiburada',
          price: '420 TL',
          hsl: 'Sıcak Metal (HSL 92%)',
          swatch: '#D4AF37',
          url: 'https://www.hepsiburada.com/ara?q=altin+halka+kupe',
        },
        {
          name: 'Ekru Deri Yapısal Tote Çanta',
          store: 'Trendyol',
          price: '1.090 TL',
          hsl: 'Temiz Nötr (HSL 94%)',
          swatch: '#EDE7DC',
          url: 'https://www.trendyol.com/sr?q=ekru+deri+tote+canta',
        },
      ],
    },
  ],
  Elbise: [
    {
      styleName: 'Akdeniz Minimal',
      moodTag: 'Doğal & Hafif',
      items: [
        {
          name: 'Toprak Tonu Süet Loafer',
          store: 'Hepsiburada',
          price: '1.650 TL',
          hsl: 'Tamamlayıcı (HSL 96%)',
          swatch: '#6F4E37',
          url: 'https://www.hepsiburada.com/ara?q=toprak+suet+loafer',
        },
        {
          name: 'Krem Örgü Omuz Çantası',
          store: 'Trendyol',
          price: '649 TL',
          hsl: 'Nötr Denge (HSL 94%)',
          swatch: '#E6CCB2',
          url: 'https://www.trendyol.com/sr?q=krem+orgu+omuz+cantasi',
        },
        {
          name: 'Kare Çerçeve Güneş Gözlüğü',
          store: 'Hepsiburada',
          price: '520 TL',
          hsl: 'Yazlık Vurgu (HSL 92%)',
          swatch: '#543927',
          url: 'https://www.hepsiburada.com/ara?q=kare+cerceve+gunes+gozlugu',
        },
      ],
    },
    {
      styleName: 'Parisian Akşam',
      moodTag: 'Romantik & Şık',
      items: [
        {
          name: 'Siyah Bantlı Topuklu Sandalet',
          store: 'Trendyol',
          price: '1.290 TL',
          hsl: 'Zarafet (HSL 95%)',
          swatch: '#252927',
          url: 'https://www.trendyol.com/sr?q=siyah+bantli+topuklu+sandalet',
        },
        {
          name: 'İnci Detaylı Altın Kolye',
          store: 'Hepsiburada',
          price: '390 TL',
          hsl: 'Parlak Denge (HSL 93%)',
          swatch: '#D4AF37',
          url: 'https://www.hepsiburada.com/ara?q=inci+detayli+altin+kolye',
        },
        {
          name: 'Siyah Saten El Çantası',
          store: 'Trendyol',
          price: '740 TL',
          hsl: 'Gece Uyumu (HSL 96%)',
          swatch: '#1F2421',
          url: 'https://www.trendyol.com/sr?q=siyah+saten+el+cantasi',
        },
      ],
    },
    {
      styleName: 'Rahat Hafta Sonu',
      moodTag: 'Günlük & Ferah',
      items: [
        {
          name: 'Açık Mavi Oversize Denim Ceket',
          store: 'Trendyol',
          price: '1.150 TL',
          hsl: 'Soğuk Denge (HSL 94%)',
          swatch: '#6B88A4',
          url: 'https://www.trendyol.com/sr?q=acik+mavi+oversize+denim+ceket',
        },
        {
          name: 'Bej Kanvas Tote Çanta',
          store: 'Hepsiburada',
          price: '440 TL',
          hsl: 'Doğal Ton (HSL 96%)',
          swatch: '#D6C7B2',
          url: 'https://www.hepsiburada.com/ara?q=bej+kanvas+tote+canta',
        },
        {
          name: 'Beyaz Bağcıklı Kanvas Sneaker',
          store: 'Trendyol',
          price: '990 TL',
          hsl: 'Günlük Rahat (HSL 95%)',
          swatch: '#FAF9F6',
          url: 'https://www.trendyol.com/sr?q=beyaz+kanvas+sneaker',
        },
      ],
    },
  ],
  'Dış Giyim': [
    {
      styleName: 'Monokrom Kış',
      moodTag: 'Sıcak & Sofistike',
      items: [
        {
          name: 'Ekru Balıkçı Yaka Triko',
          store: 'Trendyol',
          price: '790 TL',
          hsl: 'Sıcak Uyum (HSL 97%)',
          swatch: '#F5EFE6',
          url: 'https://www.trendyol.com/sr?q=ekru+balikci+yaka+triko',
        },
        {
          name: 'Orman Yeşili Kaşmir Atkı',
          store: 'Hepsiburada',
          price: '540 TL',
          hsl: 'Kontrast (HSL 93%)',
          swatch: '#1B4332',
          url: 'https://www.hepsiburada.com/ara?q=orman+yesili+atki',
        },
        {
          name: 'Krem Yün Bere',
          store: 'Trendyol',
          price: '280 TL',
          hsl: 'Ton Sür Ton (HSL 95%)',
          swatch: '#E7E2D8',
          url: 'https://www.trendyol.com/sr?q=krem+yun+bere',
        },
      ],
    },
    {
      styleName: 'Şehirli Street',
      moodTag: 'Rahat Katman',
      items: [
        {
          name: 'Antrasit Wide Leg Pantolon',
          store: 'Trendyol',
          price: '1.080 TL',
          hsl: 'Dengeli Ton (HSL 95%)',
          swatch: '#3D4240',
          url: 'https://www.trendyol.com/sr?q=antrasit+wide+leg+pantolon',
        },
        {
          name: 'Acı Kahve Deri Chelsea Bot',
          store: 'Hepsiburada',
          price: '2.190 TL',
          hsl: 'Toprak Devamlılık (HSL 96%)',
          swatch: '#543927',
          url: 'https://www.hepsiburada.com/ara?q=kahverengi+deri+chelsea+bot',
        },
        {
          name: 'Siyah Deri Çapraz Çanta',
          store: 'Trendyol',
          price: '890 TL',
          hsl: 'Şehirli Nötr (HSL 94%)',
          swatch: '#252927',
          url: 'https://www.trendyol.com/sr?q=siyah+deri+capraz+canta',
        },
      ],
    },
    {
      styleName: 'Parisian Gündüz',
      moodTag: 'Zarif & Zamansız',
      items: [
        {
          name: 'Çizgili Pamuklu Triko Kazak',
          store: 'Trendyol',
          price: '720 TL',
          hsl: 'Klasik Desen (HSL 94%)',
          swatch: '#2C3E50',
          url: 'https://www.trendyol.com/sr?q=cizgili+triko+kazak',
        },
        {
          name: 'Bordo Mini Omuz Çantası',
          store: 'Hepsiburada',
          price: '890 TL',
          hsl: 'Vurgu Rengi (HSL 92%)',
          swatch: '#7A2E34',
          url: 'https://www.hepsiburada.com/ara?q=bordo+mini+omuz+cantasi',
        },
        {
          name: 'Siyah Deri Bilekte Bot',
          store: 'Trendyol',
          price: '1.850 TL',
          hsl: 'Klasik Denge (HSL 95%)',
          swatch: '#252927',
          url: 'https://www.trendyol.com/sr?q=siyah+deri+bilekte+bot',
        },
      ],
    },
  ],
  'Üst Giyim': [
    {
      styleName: 'Akıllı Günlük',
      moodTag: 'Ofis & Kahve',
      items: [
        {
          name: 'Yüksek Bel Mom Jean',
          store: 'Hepsiburada',
          price: '980 TL',
          hsl: 'Klasik Denim (HSL 95%)',
          swatch: '#3A5A78',
          url: 'https://www.hepsiburada.com/ara?q=yuksek+bel+mom+jean',
        },
        {
          name: 'Taba Deri Kemer',
          store: 'Trendyol',
          price: '390 TL',
          hsl: 'Sıcak Vurgu (HSL 93%)',
          swatch: '#8D5B4C',
          url: 'https://www.trendyol.com/sr?q=taba+deri+kemer',
        },
        {
          name: 'Beyaz Deri Minimal Sneaker',
          store: 'Hepsiburada',
          price: '1.450 TL',
          hsl: 'Ferahlık (HSL 96%)',
          swatch: '#FAF9F6',
          url: 'https://www.hepsiburada.com/ara?q=beyaz+minimal+deri+sneaker',
        },
      ],
    },
    {
      styleName: 'Old Money / Bej Ton',
      moodTag: 'Monokrom & Lüks',
      items: [
        {
          name: 'Krem Pileli Kumaş Pantolon',
          store: 'Trendyol',
          price: '1.190 TL',
          hsl: 'Ton Sür Ton (HSL 98%)',
          swatch: '#ECE5D8',
          url: 'https://www.trendyol.com/sr?q=krem+pileli+kumas+pantolon',
        },
        {
          name: 'Vizon Süet Babet',
          store: 'Hepsiburada',
          price: '1.120 TL',
          hsl: 'Yumuşak Geçiş (HSL 94%)',
          swatch: '#9C8265',
          url: 'https://www.hepsiburada.com/ara?q=vizon+suet+babet',
        },
        {
          name: 'Altın Halka Küpe',
          store: 'Trendyol',
          price: '280 TL',
          hsl: 'Sıcak Metal (HSL 92%)',
          swatch: '#D4AF37',
          url: 'https://www.trendyol.com/sr?q=altin+halka+kupe',
        },
      ],
    },
    {
      styleName: 'Modern Gece',
      moodTag: 'Minimalist Şık',
      items: [
        {
          name: 'Siyah Saten Midi Etek',
          store: 'Trendyol',
          price: '890 TL',
          hsl: 'Doku Kontrastı (HSL 96%)',
          swatch: '#252927',
          url: 'https://www.trendyol.com/sr?q=siyah+saten+midi+etek',
        },
        {
          name: 'Gümüş Minimal Clutch Çanta',
          store: 'Hepsiburada',
          price: '680 TL',
          hsl: 'Soğuk Metal (HSL 91%)',
          swatch: '#9AA0A6',
          url: 'https://www.hepsiburada.com/ara?q=gumus+minimal+clutch+canta',
        },
        {
          name: 'Siyah Stiletto Topuklu Ayakkabı',
          store: 'Trendyol',
          price: '1.390 TL',
          hsl: 'Gece Şıklığı (HSL 95%)',
          swatch: '#1F2421',
          url: 'https://www.trendyol.com/sr?q=siyah+stiletto+ayakkabi',
        },
      ],
    },
  ],
};

function stableHash(input: string): number {
  let hash = 0;
  for (let i = 0; i < input.length; i++) {
    hash = (hash * 31 + input.charCodeAt(i)) >>> 0;
  }
  return hash;
}

/**
 * Returns a varied, non-repeating outfit pairing for the given product and
 * rotation index so every garment feels freshly styled.
 */
export function getOutfitLookForProduct(
  product: Product,
  rotationIndex: number = 0
): OutfitLook {
  const pool = OUTFIT_POOL[product.category] || OUTFIT_POOL['Alt Giyim'];
  const baseIdx = stableHash(`${product.id}:${product.colorHex}:${product.name}`);
  const idx = (baseIdx + Math.max(0, rotationIndex)) % pool.length;
  return pool[idx];
}

export function getOutfitPoolSize(category: CategoryKey): number {
  return (OUTFIT_POOL[category] || OUTFIT_POOL['Alt Giyim']).length;
}
