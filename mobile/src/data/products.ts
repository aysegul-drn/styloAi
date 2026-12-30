import { Product } from '../types/stylo';

export const INITIAL_PRODUCTS: Product[] = [
  {
    id: 'keten-elbise',
    name: 'Keten Midi Elbise',
    marketplace: 'Trendyol',
    category: 'Elbise',
    shape: 'dress',
    price: '1.299 TL',
    fabric: '%70 Keten, %30 Pamuk',
    stretch: 'Düşük Esneklik',
    fitType: 'Rahat Kesim',
    colorHex: '#2D6A4F',
    accentHex: '#D8F3DC',
    recommendedSize: 'M',
    sourceUrl: 'https://www.trendyol.com/keten-midi-elbise-p-84920',
    warnings: [
      'Doğal keten kumaş ilk yıkamada %2–3 çekme yapabilir; esneme payı düşüktür.',
      'Bel kuşağı ayarlanabilir olduğu için orta bölümde ekstra konfor sağlar.',
    ],
    sizes: {
      S: {
        score: 76,
        label: 'Sıkı Kalıp Uyumu',
        summary:
          'S beden omuz hattında tam oturur ancak doğal keten kumaşın esneme payı düşük olduğundan göğüs ve basen bölgesinde hareket ederken gerginlik oluşturabilir.',
        regions: [
          { name: 'Omuz', status: 'Tam Uyum', pct: 88, tone: 'good' },
          { name: 'Göğüs', status: 'Biraz Dar', pct: 68, tone: 'warn' },
          { name: 'Bel', status: 'Tam Uyum', pct: 84, tone: 'good' },
          { name: 'Basen', status: 'Biraz Dar', pct: 64, tone: 'warn' },
          { name: 'Boy', status: 'İdeal Midi', pct: 90, tone: 'good' },
        ],
      },
      M: {
        score: 92,
        label: 'Mükemmel Kalıp Uyumu',
        summary:
          'M beden, ürünün rahat kesim formunu tam olarak korur. Omuz ve göğüs hattında konforlu bir döküm sunarken bel kuşağıyla istenen form kolayca yakalanır.',
        regions: [
          { name: 'Omuz', status: 'İdeal', pct: 95, tone: 'good' },
          { name: 'Göğüs', status: 'Rahat', pct: 92, tone: 'good' },
          { name: 'Bel', status: 'Ayarlanabilir', pct: 94, tone: 'good' },
          { name: 'Basen', status: 'Rahat Döküm', pct: 90, tone: 'good' },
          { name: 'Boy', status: 'İdeal Midi', pct: 91, tone: 'good' },
        ],
      },
      L: {
        score: 81,
        label: 'Geniş / Dökümlü Uyum',
        summary:
          'L beden daha salaş bir silüet sunar. Omuz dikişleri hafifçe aşağı inebilir; özellikle daha bol ve havadar bir yazlık kullanım tercih ediyorsanız değerlendirebilirsiniz.',
        regions: [
          { name: 'Omuz', status: 'Hafif Geniş', pct: 74, tone: 'warn' },
          { name: 'Göğüs', status: 'Bol', pct: 80, tone: 'good' },
          { name: 'Bel', status: 'Kuşakla Toplanır', pct: 85, tone: 'good' },
          { name: 'Basen', status: 'Çok Rahat', pct: 88, tone: 'good' },
          { name: 'Boy', status: 'Uzun Midi', pct: 82, tone: 'good' },
        ],
      },
    },
    complements: [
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
    ],
    combinability: 'Yüksek (8+ Kombin)',
  },
  {
    id: 'kase-kaban',
    name: 'Oversize Kaşe Kaban',
    marketplace: 'Zara',
    category: 'Dış Giyim',
    shape: 'coat',
    price: '3.490 TL',
    fabric: '%60 Yün, %40 Polyester',
    stretch: 'Esneme Yok',
    fitType: 'Oversize Kalıp',
    colorHex: '#6F4E37',
    accentHex: '#EDE0D4',
    recommendedSize: 'S',
    sourceUrl: 'https://www.zara.com/tr/oversize-kase-kaban-p-3041',
    warnings: [
      'Düşük omuzlu oversize kalıptır; kalın kazaklarla giyilse bile kendi bedeninizden bir beden küçük daha dengeli durur.',
      'Kuru temizleme önerilir, astarlı yapısı formunu korur.',
    ],
    sizes: {
      S: {
        score: 94,
        label: 'Mükemmel Kalıp Uyumu',
        summary:
          'Ürün oversize kalıpla üretildiği için S beden hem kalın trikolarla katmanlı giyime izin verir hem de omuz ve kol boyunda dengeli bir duruş sağlar.',
        regions: [
          { name: 'Omuz', status: 'Dengeli Düşük', pct: 95, tone: 'good' },
          { name: 'Göğüs', status: 'Katmanlamaya Uygun', pct: 94, tone: 'good' },
          { name: 'Bel', status: 'Düz Kesim', pct: 92, tone: 'good' },
          { name: 'Basen', status: 'Rahat', pct: 95, tone: 'good' },
          { name: 'Boy', status: 'Diz Altı İdeal', pct: 93, tone: 'good' },
        ],
      },
      M: {
        score: 84,
        label: 'Ekstra Bol Uyum',
        summary:
          'M beden belirgin bir oversize görünüm verir. Kol boyu bilek hizasını hafifçe geçebilir; çok geniş dış giyim sevenler için uygundur.',
        regions: [
          { name: 'Omuz', status: 'Geniş', pct: 80, tone: 'warn' },
          { name: 'Göğüs', status: 'Çok Rahat', pct: 88, tone: 'good' },
          { name: 'Bel', status: 'Bol', pct: 84, tone: 'good' },
          { name: 'Basen', status: 'Bol', pct: 86, tone: 'good' },
          { name: 'Boy', status: 'Uzun', pct: 82, tone: 'good' },
        ],
      },
      L: {
        score: 69,
        label: 'Kalıp Fazla Geniş',
        summary:
          'L beden bu modelin geniş kesimiyle birleştiğinde omuz ve kol hacminde gereğinden fazla bolluk oluşturabilir.',
        regions: [
          { name: 'Omuz', status: 'Çok Geniş', pct: 62, tone: 'warn' },
          { name: 'Göğüs', status: 'Aşırı Bol', pct: 70, tone: 'warn' },
          { name: 'Bel', status: 'Aşırı Bol', pct: 72, tone: 'warn' },
          { name: 'Basen', status: 'Bol', pct: 76, tone: 'good' },
          { name: 'Boy', status: 'Bileğe Yakın', pct: 68, tone: 'warn' },
        ],
      },
    },
    complements: [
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
    ],
    combinability: 'Çok Yüksek (12+ Kombin)',
  },
  {
    id: 'mom-jean',
    name: 'Yüksek Bel Mom Jean',
    marketplace: 'Hepsiburada',
    category: 'Alt Giyim',
    shape: 'jeans',
    price: '980 TL',
    fabric: '%98 Pamuk, %2 Elastan',
    stretch: 'Hafif Esnek',
    fitType: 'Yüksek Bel / Havuç Kesim',
    colorHex: '#3A5A78',
    accentHex: '#DCE8F2',
    recommendedSize: 'M',
    sourceUrl: 'https://www.hepsiburada.com/yuksek-bel-mom-jean',
    warnings: [
      '%2 elastan içeriği gün içinde diz yapmadan hafif esneme konforu sunar.',
      'Yüksek bel kesimi nedeniyle bel ölçünüzle uyumlu bedeni seçmek kritik önem taşır.',
    ],
    sizes: {
      S: {
        score: 78,
        label: 'Belde Sıkı Uyum',
        summary:
          'S beden paça ve bacak formunda şık dursa da yüksek bel bandı otururken sıkı hissettirebilir.',
        regions: [
          { name: 'Omuz', status: 'Geçersiz', pct: 100, tone: 'neutral' },
          { name: 'Göğüs', status: 'Geçersiz', pct: 100, tone: 'neutral' },
          { name: 'Bel', status: 'Sıkı', pct: 70, tone: 'warn' },
          { name: 'Basen', status: 'Tam Oturan', pct: 80, tone: 'good' },
          { name: 'Boy', status: 'Bilek Hizası', pct: 90, tone: 'good' },
        ],
      },
      M: {
        score: 91,
        label: 'Mükemmel Kalıp Uyumu',
        summary:
          'M beden bel hattında boşluk bırakmadan konforla oturur ve mom jean karakteristiği olan rahat basen dökümünü yakalar.',
        regions: [
          { name: 'Omuz', status: 'Geçersiz', pct: 100, tone: 'neutral' },
          { name: 'Göğüs', status: 'Geçersiz', pct: 100, tone: 'neutral' },
          { name: 'Bel', status: 'Tam Uyum', pct: 93, tone: 'good' },
          { name: 'Basen', status: 'İdeal Rahatlık', pct: 91, tone: 'good' },
          { name: 'Boy', status: 'Bilek Hizası', pct: 90, tone: 'good' },
        ],
      },
      L: {
        score: 80,
        label: 'Rahat / Kemerli Kullanım',
        summary:
          'L beden bel kısmında hafif pay bırakabilir; deri kemerle birlikte daha gevşek bir sokak stili oluşturmak için tercih edilebilir.',
        regions: [
          { name: 'Omuz', status: 'Geçersiz', pct: 100, tone: 'neutral' },
          { name: 'Göğüs', status: 'Geçersiz', pct: 100, tone: 'neutral' },
          { name: 'Bel', status: 'Hafif Bol', pct: 76, tone: 'warn' },
          { name: 'Basen', status: 'Çok Rahat', pct: 86, tone: 'good' },
          { name: 'Boy', status: 'Tam Boy', pct: 84, tone: 'good' },
        ],
      },
    },
    complements: [
      {
        name: 'Kırık Beyaz Poplin Gömlek',
        store: 'Trendyol',
        price: '720 TL',
        hsl: 'Klasik (HSL 98%)',
        swatch: '#FAF9F6',
        url: 'https://www.trendyol.com/sr?q=kirik+beyaz+poplin+gomlek',
      },
      {
        name: 'Taba Deri Kemer',
        store: 'Hepsiburada',
        price: '390 TL',
        hsl: 'Sıcak Vurgu (HSL 92%)',
        swatch: '#8D5B4C',
        url: 'https://www.hepsiburada.com/ara?q=taba+deri+kemer',
      },
    ],
    combinability: 'Çok Yüksek (15+ Kombin)',
  },
  {
    id: 'keten-blazer',
    name: 'Kruvaze Keten Blazer',
    marketplace: 'Trendyol',
    category: 'Üst Giyim',
    shape: 'blazer',
    price: '1.890 TL',
    fabric: '%55 Keten, %45 Viskon',
    stretch: 'Düşük Esneklik',
    fitType: 'Normal Kesim',
    colorHex: '#A68A64',
    accentHex: '#EDE0D4',
    recommendedSize: 'M',
    sourceUrl: 'https://www.trendyol.com/kruvaze-keten-blazer-p-99210',
    warnings: [
      'Vatkalı omuz yapısı net bir silüet verir; omuz ölçünüzle birebir eşleşmesi önemlidir.',
      'Viskon karışımı saf ketene göre kırışmayı azaltır.',
    ],
    sizes: {
      S: {
        score: 82,
        label: 'Net / Dar Uyum',
        summary:
          'S beden düğmeler açık kullanıldığında şık bir form sunar, ancak düğmeler kapatıldığında göğüs hattında hafif gerilme yapabilir.',
        regions: [
          { name: 'Omuz', status: 'Tam', pct: 85, tone: 'good' },
          { name: 'Göğüs', status: 'Hafif Dar', pct: 75, tone: 'warn' },
          { name: 'Bel', status: 'Tam', pct: 84, tone: 'good' },
          { name: 'Basen', status: 'Tam', pct: 82, tone: 'good' },
          { name: 'Boy', status: 'Kalça Hizası', pct: 88, tone: 'good' },
        ],
      },
      M: {
        score: 90,
        label: 'Mükemmel Kalıp Uyumu',
        summary:
          'M beden vatkalı omuz çizgisini tam hizalar; hem tişört hem de ince gömlek üzerine rahatça kapanır.',
        regions: [
          { name: 'Omuz', status: 'İdeal Hiza', pct: 92, tone: 'good' },
          { name: 'Göğüs', status: 'Rahat', pct: 90, tone: 'good' },
          { name: 'Bel', status: 'Dengeli', pct: 89, tone: 'good' },
          { name: 'Basen', status: 'Rahat', pct: 90, tone: 'good' },
          { name: 'Boy', status: 'Kalça Hizası', pct: 91, tone: 'good' },
        ],
      },
      L: {
        score: 79,
        label: 'Rahat / Oversize Etki',
        summary:
          'L beden omuzda hafif taşma yapabilir; daha maskülen ve bol bir ceket görünümü için uygundur.',
        regions: [
          { name: 'Omuz', status: 'Hafif Geniş', pct: 74, tone: 'warn' },
          { name: 'Göğüs', status: 'Bol', pct: 82, tone: 'good' },
          { name: 'Bel', status: 'Bol', pct: 80, tone: 'good' },
          { name: 'Basen', status: 'Çok Rahat', pct: 84, tone: 'good' },
          { name: 'Boy', status: 'Uzun', pct: 78, tone: 'good' },
        ],
      },
    },
    complements: [
      {
        name: 'Yüksek Bel Mom Jean',
        store: 'Hepsiburada',
        price: '980 TL',
        hsl: 'Akıllı Günlük (HSL 95%)',
        swatch: '#3A5A78',
        url: 'https://www.hepsiburada.com/yuksek-bel-mom-jean',
      },
      {
        name: 'Altın Halka Küpe',
        store: 'Trendyol',
        price: '280 TL',
        hsl: 'Sıcak Metal (HSL 91%)',
        swatch: '#D4AF37',
        url: 'https://www.trendyol.com/sr?q=altin+halka+kupe',
      },
    ],
    combinability: 'Yüksek (10+ Kombin)',
  },
];

export const SAMPLE_LINKS = [
  {
    productId: 'keten-elbise',
    label: 'Trendyol · Keten Elbise',
    url: 'https://www.trendyol.com/keten-midi-elbise-p-84920',
  },
  {
    productId: 'kase-kaban',
    label: 'Zara · Kaşe Kaban',
    url: 'https://www.zara.com/tr/oversize-kase-kaban-p-3041',
  },
  {
    productId: 'mom-jean',
    label: 'Hepsiburada · Mom Jean',
    url: 'https://www.hepsiburada.com/yuksek-bel-mom-jean',
  },
] as const;
