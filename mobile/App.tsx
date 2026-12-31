import AsyncStorage from '@react-native-async-storage/async-storage';
import * as Clipboard from 'expo-clipboard';
import * as Linking from 'expo-linking';
import { StatusBar } from 'expo-status-bar';
import React, { useCallback, useEffect, useRef, useState } from 'react';
import {
  ActivityIndicator,
  Alert,
  Modal,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  View,
} from 'react-native';
import { SafeAreaProvider, SafeAreaView } from 'react-native-safe-area-context';
import {
  AlertTriangleIcon,
  CubeReportIcon,
  MoonIcon,
  SearchIcon,
  ShirtWardrobeIcon,
  StarIcon,
  StyloLogoIcon,
  SunIcon,
  UserProfileIcon,
} from './src/components/SvgIllustrations';
import { INITIAL_PRODUCTS } from './src/data/products';
import {
  SelectableCategory,
  getRecommendedSizeForProfile,
  isValidProductUrl,
  recategorizeProduct,
  resolveProductFromInput,
} from './src/engine/fitEngine';
import { AuthScreen } from './src/screens/AuthScreen';
import { CabinScreen } from './src/screens/CabinScreen';
import { DiscoverScreen } from './src/screens/DiscoverScreen';
import { OnboardingScreen } from './src/screens/OnboardingScreen';
import { ProfileScreen } from './src/screens/ProfileScreen';
import { ReportScreen } from './src/screens/ReportScreen';
import { WardrobeScreen } from './src/screens/WardrobeScreen';
import { generatePhotorealisticVton } from './src/services/aiVtonService';
import { fetchProductLinkMetadata } from './src/services/productLinkExtractor';
import { DARK_COLORS, LIGHT_COLORS } from './src/theme/colors';
import {
  BodyProfile,
  GarmentPlacement,
  Product,
  QuotaState,
  SizeKey,
  TabKey,
  UserAccount,
  WardrobeCategory,
  WardrobeSubTab,
} from './src/types/stylo';
import {
  pickImageFromGallery,
  takePhotoWithCamera,
} from './src/utils/photoPicker';

const STORAGE_KEY = '@styloai_persisted_state_v1';

const DEFAULT_PROFILE: BodyProfile = {
  height: 168,
  chest: 90,
  waist: 72,
  hip: 98,
  shoulder: 40,
  fitPref: 'Normal',
};

const DEFAULT_QUOTA: QuotaState = {
  dailyRemaining: 3,
  dailyTotal: 5,
  monthlyRemaining: 18,
  monthlyTotal: 30,
};

const SUBTITLES: Record<TabKey, string> = {
  discover: 'Ürün Çözümleme & Keşfet',
  report: 'Deterministik Beden Raporu',
  cabin: 'Sihirli Kabin (VTON)',
  wardrobe: 'Dijital Gardırop & Kıyas',
  profile: 'Ölçüler & KVKK Merkezi',
};

const AI_REPORT_REASONS = [
  'Kıyafet kalıbı hatalı yerleşti',
  'Renk veya doku orijinalden farklı',
  'Diğer içerik güvenliği bildirimi',
];

function StyloAppContent() {
  const [hydrated, setHydrated] = useState<boolean>(false);
  const [accounts, setAccounts] = useState<UserAccount[]>([]);
  const [currentUserId, setCurrentUserId] = useState<string | null>(null);
  const [onboardingCompleted, setOnboardingCompleted] = useState<boolean>(false);

  const [activeTab, setActiveTab] = useState<TabKey>('discover');
  const [darkMode, setDarkMode] = useState<boolean>(false);
  const [products, setProducts] = useState<Product[]>(INITIAL_PRODUCTS);
  const [selectedProductId, setSelectedProductId] = useState<string>('keten-elbise');
  const [selectedSize, setSelectedSize] = useState<SizeKey>('M');
  const [wardrobeSubTab, setWardrobeSubTab] = useState<WardrobeSubTab>('items');
  const [wardrobeCategory, setWardrobeCategory] = useState<WardrobeCategory>('Tümü');
  const [savedIds, setSavedIds] = useState<string[]>([
    'keten-elbise',
    'kase-kaban',
    'mom-jean',
    'keten-blazer',
  ]);
  const [compareA, setCompareA] = useState<string>('keten-elbise');
  const [compareB, setCompareB] = useState<string>('keten-blazer');
  const [quota, setQuota] = useState<QuotaState>(DEFAULT_QUOTA);
  const [baSliderPct, setBaSliderPct] = useState<number>(52);
  const [profile, setProfile] = useState<BodyProfile>(DEFAULT_PROFILE);
  const [kvkkAiConsent, setKvkkAiConsent] = useState<boolean>(true);
  const [urlInput, setUrlInput] = useState<string>('');
  const [selectedCategoryOverride, setSelectedCategoryOverride] =
    useState<SelectableCategory | null>(null);
  const [customProductTitle, setCustomProductTitle] = useState<string>('');
  const [analysisError, setAnalysisError] = useState<string | null>(null);
  const [uploadedScreenshotName, setUploadedScreenshotName] = useState<string | null>(null);
  const [uploadedScreenshotUri, setUploadedScreenshotUri] = useState<string | undefined>(
    undefined
  );
  const [userPhotoUri, setUserPhotoUri] = useState<string | null>(null);
  const [apiBaseUrl, setApiBaseUrl] = useState<string>('');
  const [hfToken, setHfToken] = useState<string>('');
  const [falApiKey, setFalApiKey] = useState<string>('');
  const [vtonResults, setVtonResults] = useState<
    Record<string, { uri: string; provider: string }>
  >({});
  const [placements, setPlacements] = useState<Record<string, GarmentPlacement>>({});
  const [cabinTouchActive, setCabinTouchActive] = useState<boolean>(false);

  // Overlays & Modals
  const [analysisStep, setAnalysisStep] = useState<number>(0); // 0 = hidden, 1..3 = active step
  const [isGeneratingVton, setIsGeneratingVton] = useState<boolean>(false);
  const [vtonQueueMessage, setVtonQueueMessage] = useState<string | null>(null);
  const [activeModal, setActiveModal] = useState<'reportAi' | 'deleteAccount' | null>(null);
  const [snackbarMessage, setSnackbarMessage] = useState<string | null>(null);

  const scrollRef = useRef<ScrollView | null>(null);
  const snackbarTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const activeTimersRef = useRef<ReturnType<typeof setTimeout>[]>([]);
  const hydratedRef = useRef<boolean>(false);

  const colors = darkMode ? DARK_COLORS : LIGHT_COLORS;
  const currentUser =
    currentUserId ? accounts.find((a) => a.id === currentUserId) || null : null;
  const currentProduct =
    products.find((p) => p.id === selectedProductId) || products[0];

  const scheduleTimer = useCallback((fn: () => void, ms: number) => {
    const id = setTimeout(() => {
      activeTimersRef.current = activeTimersRef.current.filter((t) => t !== id);
      fn();
    }, ms);
    activeTimersRef.current.push(id);
    return id;
  }, []);

  useEffect(() => {
    return () => {
      if (snackbarTimerRef.current) clearTimeout(snackbarTimerRef.current);
      activeTimersRef.current.forEach((t) => clearTimeout(t));
      activeTimersRef.current = [];
    };
  }, []);

  const showSnackbar = useCallback((msg: string) => {
    setSnackbarMessage(msg);
    if (snackbarTimerRef.current) {
      clearTimeout(snackbarTimerRef.current);
    }
    snackbarTimerRef.current = setTimeout(() => {
      setSnackbarMessage(null);
    }, 2800);
  }, []);

  // Hydrate persisted state
  useEffect(() => {
    (async () => {
      try {
        const raw = await AsyncStorage.getItem(STORAGE_KEY);
        if (raw) {
          const parsed = JSON.parse(raw);
          if (typeof parsed.darkMode === 'boolean') setDarkMode(parsed.darkMode);
          if (Array.isArray(parsed.accounts)) setAccounts(parsed.accounts);
          if (typeof parsed.currentUserId === 'string') {
            setCurrentUserId(parsed.currentUserId);
          }
          if (typeof parsed.onboardingCompleted === 'boolean') {
            setOnboardingCompleted(parsed.onboardingCompleted);
          }
          if (Array.isArray(parsed.savedIds)) setSavedIds(parsed.savedIds);
          if (parsed.profile) setProfile(parsed.profile);
          if (parsed.quota) setQuota(parsed.quota);
          if (typeof parsed.kvkkAiConsent === 'boolean')
            setKvkkAiConsent(parsed.kvkkAiConsent);
          if (typeof parsed.apiBaseUrl === 'string') setApiBaseUrl(parsed.apiBaseUrl);
          if (typeof parsed.hfToken === 'string') setHfToken(parsed.hfToken);
          if (typeof parsed.falApiKey === 'string') setFalApiKey(parsed.falApiKey);
          if (typeof parsed.userPhotoUri === 'string')
            setUserPhotoUri(parsed.userPhotoUri);
          if (parsed.vtonResults && typeof parsed.vtonResults === 'object') {
            setVtonResults(parsed.vtonResults);
          }
          if (parsed.placements && typeof parsed.placements === 'object') {
            setPlacements(parsed.placements);
          }
          if (Array.isArray(parsed.customProducts) && parsed.customProducts.length > 0) {
            const initialIds = new Set(INITIAL_PRODUCTS.map((p) => p.id));
            const validCustoms = parsed.customProducts.filter(
              (p: Product) => p && typeof p.id === 'string' && !initialIds.has(p.id)
            );
            if (validCustoms.length > 0) {
              setProducts([...validCustoms, ...INITIAL_PRODUCTS]);
            }
          }
        }
      } catch {
        // Default state fallback
      } finally {
        hydratedRef.current = true;
        setHydrated(true);
      }
    })();
  }, []);

  // Persist user preferences, session, custom products, placements & profile
  useEffect(() => {
    if (!hydratedRef.current) return;
    const initialIds = new Set(INITIAL_PRODUCTS.map((p) => p.id));
    const customProducts = products.filter((p) => !initialIds.has(p.id)).slice(0, 25);
    AsyncStorage.setItem(
      STORAGE_KEY,
      JSON.stringify({
        darkMode,
        accounts,
        currentUserId,
        onboardingCompleted,
        savedIds,
        profile,
        quota,
        kvkkAiConsent,
        apiBaseUrl,
        hfToken,
        falApiKey,
        userPhotoUri,
        vtonResults,
        placements,
        customProducts,
      })
    ).catch(() => undefined);
  }, [
    darkMode,
    accounts,
    currentUserId,
    onboardingCompleted,
    savedIds,
    profile,
    quota,
    kvkkAiConsent,
    apiBaseUrl,
    hfToken,
    falApiKey,
    userPhotoUri,
    vtonResults,
    placements,
    products,
  ]);

  // Deep link handler (styloai://...)
  useEffect(() => {
    const sub = Linking.addEventListener('url', ({ url }) => {
      if (url && /^https?:\/\//i.test(url)) {
        setUrlInput(url);
        setActiveTab('discover');
        showSnackbar('Paylaşılan ürün bağlantısı alındı.');
      }
    });
    return () => sub.remove();
  }, [showSnackbar]);

  const switchTab = useCallback((tab: TabKey) => {
    setActiveTab(tab);
    scrollRef.current?.scrollTo({ y: 0, animated: false });
  }, []);

  const handlePasteClipboard = async () => {
    try {
      const text = await Clipboard.getStringAsync();
      if (text && text.trim()) {
        setUrlInput(text.trim());
        showSnackbar('Panodaki bağlantı yapıştırıldı.');
      } else {
        showSnackbar('Panoda kopyalanmış metin bulunamadı.');
      }
    } catch {
      showSnackbar('Pano okunamadı.');
    }
  };

  const handleFillSampleLink = (productId: string, url: string) => {
    setSelectedProductId(productId);
    const prod = products.find((p) => p.id === productId) || products[0];
    setSelectedSize(getRecommendedSizeForProfile(prod, profile));
    setUrlInput(url);
    setSelectedCategoryOverride(null);
    setCustomProductTitle('');
    setAnalysisError(null);
    showSnackbar('Örnek ürün bağlantısı dolduruldu.');
  };

  const handlePickScreenshot = async (crop: boolean = false) => {
    const res = await pickImageFromGallery({ allowsEditing: crop });
    if (res.cancelled) return;
    if (res.errorMessage || !res.uri) {
      showSnackbar(res.errorMessage || 'Ürün görseli seçilemedi.');
      return;
    }
    setUploadedScreenshotUri(res.uri);
    setUploadedScreenshotName(`${res.fileName || 'urun_gorseli.jpg'} (Hazır)`);
    setAnalysisError(null);
    showSnackbar('Ürün görseli eklendi, üzerinde aynen gösterilecek.');
  };

  const handleAttachProductImage = async (productId: string, crop: boolean) => {
    const res = await pickImageFromGallery({ allowsEditing: crop });
    if (res.cancelled) return;
    if (res.errorMessage || !res.uri) {
      showSnackbar(res.errorMessage || 'Ürün görseli seçilemedi.');
      return;
    }
    setProducts((prev) =>
      prev.map((p) =>
        p.id === productId
          ? { ...p, screenshotUri: res.uri!, imageUri: res.uri! }
          : p
      )
    );
    setVtonResults((prev) => {
      const copy = { ...prev };
      delete copy[productId];
      return copy;
    });
    showSnackbar('Ürün görseli güncellendi; AI giydirme için hazır.');
  };

  const handlePickUserPhoto = async () => {
    const res = await pickImageFromGallery();
    if (res.cancelled) return;
    if (res.errorMessage || !res.uri) {
      showSnackbar(res.errorMessage || 'Fotoğraf seçilemedi.');
      return;
    }
    setUserPhotoUri(res.uri);
    setVtonResults({});
    showSnackbar('Tam boy fotoğraf özel yerel depolamaya kaydedildi.');
  };

  const handleTakeUserPhoto = async () => {
    const res = await takePhotoWithCamera();
    if (res.cancelled) return;
    if (res.errorMessage || !res.uri) {
      showSnackbar(res.errorMessage || 'Kamera açılamadı.');
      return;
    }
    setUserPhotoUri(res.uri);
    setVtonResults({});
    showSnackbar('Fotoğraf çekildi ve özel yerel depolamaya kaydedildi.');
  };

  const handleStartAnalysis = async () => {
    if (analysisStep > 0) return; // Prevent double-tap
    if (!kvkkAiConsent) {
      showSnackbar('Analiz için Profil sekmesinden AI işleme rızasını etkinleştirin.');
      switchTab('profile');
      return;
    }

    const trimmedUrl = urlInput.trim();
    const hasScreenshot = Boolean(uploadedScreenshotUri);

    if (!trimmedUrl && !hasScreenshot) {
      const msg =
        'Lütfen önce bir ürün bağlantısı yapıştırın veya ürün fotoğrafı yükleyin.';
      setAnalysisError(msg);
      showSnackbar(msg);
      return;
    }

    if (trimmedUrl && !isValidProductUrl(trimmedUrl)) {
      const msg =
        'Geçerli bir ürün bağlantısı girin (ör. https://www.trendyol.com/...) veya ürün görseli yükleyin.';
      setAnalysisError(msg);
      showSnackbar(msg);
      return;
    }

    setAnalysisError(null);
    setAnalysisStep(1);
    const step2Timer = scheduleTimer(() => setAnalysisStep(2), 550);

    // Fetch exact product og:image & title from the pasted link if URL is given
    const extractedMeta = trimmedUrl
      ? await fetchProductLinkMetadata(trimmedUrl)
      : null;

    clearTimeout(step2Timer);
    setAnalysisStep(3);

    const resolved = resolveProductFromInput(
      trimmedUrl,
      products,
      uploadedScreenshotUri,
      selectedCategoryOverride,
      customProductTitle,
      extractedMeta
    );

    scheduleTimer(() => {
      setProducts((prev) => {
        const exists = prev.some((p) => p.id === resolved.id);
        return exists
          ? prev.map((p) =>
              p.id === resolved.id
                ? {
                    ...p,
                    screenshotUri: resolved.screenshotUri || p.screenshotUri,
                    imageUri: resolved.imageUri || p.imageUri,
                  }
                : p
            )
          : [resolved, ...prev];
      });
      setSelectedProductId(resolved.id);
      const rec = getRecommendedSizeForProfile(resolved, profile);
      setSelectedSize(rec);
      setUrlInput('');
      setSelectedCategoryOverride(null);
      setCustomProductTitle('');
      setUploadedScreenshotName(null);
      setUploadedScreenshotUri(undefined);
      setAnalysisStep(0);
      switchTab('report');
      const hasRealImg = Boolean(resolved.screenshotUri || resolved.imageUri);
      showSnackbar(
        hasRealImg
          ? `${resolved.name} görseliyle birlikte hazır!`
          : `${resolved.name} (${resolved.category}) raporu hazır.`
      );
    }, 550);
  };

  const handleRecategorizeProduct = (
    productId: string,
    nextCategory: SelectableCategory
  ) => {
    setProducts((prev) =>
      prev.map((p) =>
        p.id === productId ? recategorizeProduct(p, nextCategory) : p
      )
    );
    showSnackbar(`Ürün kategorisi "${nextCategory}" olarak güncellendi.`);
  };

  const handleSelectProductAndOpenReport = (productId: string) => {
    setSelectedProductId(productId);
    const prod = products.find((p) => p.id === productId) || products[0];
    setSelectedSize(getRecommendedSizeForProfile(prod, profile));
    switchTab('report');
  };

  const handleToggleSaveWardrobe = (productId: string) => {
    setSavedIds((prev) => {
      if (prev.includes(productId)) {
        showSnackbar('Ürün gardıroptan çıkarıldı.');
        return prev.filter((id) => id !== productId);
      }
      showSnackbar('Ürün dijital gardırobuna kaydedildi.');
      return [...prev, productId];
    });
  };

  const handleStartVton = async () => {
    if (isGeneratingVton) return; // Prevent double-tap
    if (!kvkkAiConsent) {
      showSnackbar('VTON için Profil sekmesinden AI açık rızasını açmalısın.');
      return;
    }
    if (quota.dailyRemaining <= 0) {
      showSnackbar('Günlük VTON hakkın doldu. Yarın yeniden yenilenecek.');
      return;
    }
    if (!userPhotoUri) {
      Alert.alert(
        'Tam Boy Fotoğraf Gerekli',
        'Gerçek yapay zekâ sanal giydirme için önce kendi tam boy fotoğrafınızı yükleyin.',
        [
          { text: 'Vazgeç', style: 'cancel' },
          { text: 'Fotoğraf Seç', onPress: () => void handlePickUserPhoto() },
        ]
      );
      return;
    }
    if (!currentProduct.screenshotUri && !currentProduct.imageUri) {
      Alert.alert(
        'Gerçek Ürün Görseli Gerekli',
        'Bu örnek ürün yalnızca vektör çizim içeriyor. Gerçek yapay zekâ giydirme için ürünün gerçek fotoğrafını seçin veya Keşfet sekmesinden bir ürün linki çözümleyin.',
        [
          { text: 'Vazgeç', style: 'cancel' },
          {
            text: 'Ürün Fotoğrafı Seç',
            onPress: () => void handleAttachProductImage(currentProduct.id, false),
          },
        ]
      );
      return;
    }

    setIsGeneratingVton(true);
    setVtonQueueMessage('1/3 Yapay zekâ sanal giydirme hazırlanıyor...');

    try {
      const result = await generatePhotorealisticVton({
        userPhotoUri,
        product: currentProduct,
        hfToken,
        falApiKey,
        onProgress: (status) => setVtonQueueMessage(status),
      });

      setVtonResults((prev) => ({
        ...prev,
        [currentProduct.id]: {
          uri: result.localImageUri,
          provider: result.providerName,
        },
      }));
      setQuota((prev) => {
        const nextDaily = Math.max(0, prev.dailyRemaining - 1);
        const nextMonthly = Math.max(0, prev.monthlyRemaining - 1);
        showSnackbar(
          `✨ Gerçek AI giydirme tamamlandı (${result.providerName})! Kalan hak: ${nextDaily}`
        );
        return {
          ...prev,
          dailyRemaining: nextDaily,
          monthlyRemaining: nextMonthly,
        };
      });
      setBaSliderPct(88);
    } catch (err) {
      const msg = err instanceof Error ? err.message : String(err);
      Alert.alert('AI Sanal Giydirme', msg);
    } finally {
      setIsGeneratingVton(false);
      setVtonQueueMessage(null);
    }
  };

  const handleSaveProfile = (nextProfile: BodyProfile) => {
    setProfile(nextProfile);
    const rec = getRecommendedSizeForProfile(currentProduct, nextProfile);
    setSelectedSize(rec);
    showSnackbar('Ölçülerin güncellendi. Beden uyum raporları yeniden hesaplandı.');
  };

  const handleLogout = () => {
    setCurrentUserId(null);
    setActiveTab('discover');
    showSnackbar('Oturum güvenle kapatıldı.');
  };

  const handleConfirmDeleteAccount = async () => {
    setActiveModal(null);
    const deletedId = currentUserId;
    setAccounts((prev) => prev.filter((a) => a.id !== deletedId));
    setCurrentUserId(null);
    setOnboardingCompleted(false);
    setProfile(DEFAULT_PROFILE);
    setQuota(DEFAULT_QUOTA);
    setUserPhotoUri(null);
    setSavedIds(['keten-elbise', 'kase-kaban', 'mom-jean', 'keten-blazer']);
    setActiveTab('discover');
    showSnackbar('Hesap ve tüm biyometrik veriler kalıcı olarak temizlendi.');
  };

  const navItems: {
    key: TabKey;
    label: string;
    renderIcon: (color: string) => React.ReactNode;
  }[] = [
    {
      key: 'discover',
      label: 'Keşfet',
      renderIcon: (color) => <SearchIcon size={20} color={color} />,
    },
    {
      key: 'report',
      label: 'Rapor',
      renderIcon: (color) => <CubeReportIcon size={20} color={color} />,
    },
    {
      key: 'cabin',
      label: 'Kabin',
      renderIcon: (color) => <StarIcon size={20} color={color} />,
    },
    {
      key: 'wardrobe',
      label: 'Gardırop',
      renderIcon: (color) => <ShirtWardrobeIcon size={20} color={color} />,
    },
    {
      key: 'profile',
      label: 'Profil',
      renderIcon: (color) => <UserProfileIcon size={20} color={color} />,
    },
  ];

  // 1. Hydration Loading Gate (prevents flashing Login screen)
  if (!hydrated) {
    return (
      <SafeAreaView
        style={[
          styles.safeArea,
          {
            backgroundColor: colors.bgApp,
            alignItems: 'center',
            justifyContent: 'center',
          },
        ]}
        edges={['top', 'bottom', 'left', 'right']}
      >
        <StatusBar style={darkMode ? 'light' : 'dark'} backgroundColor={colors.bgApp} />
        <ActivityIndicator size="large" color={colors.primary} />
      </SafeAreaView>
    );
  }

  // 2. Authentication Gate (Email Login / Register / Forgot Password)
  if (!currentUser) {
    return (
      <SafeAreaView
        style={[styles.safeArea, { backgroundColor: colors.bgApp }]}
        edges={['top', 'bottom', 'left', 'right']}
      >
        <StatusBar style={darkMode ? 'light' : 'dark'} backgroundColor={colors.bgApp} />
        <AuthScreen
          colors={colors}
          darkMode={darkMode}
          onToggleDarkMode={() => setDarkMode((prev) => !prev)}
          accounts={accounts}
          onLoginSuccess={(acc) => {
            setCurrentUserId(acc.id);
            showSnackbar(`Hoş geldin, ${acc.fullName.split(' ')[0]}!`);
          }}
          onRegisterSuccess={(acc) => {
            setAccounts((prev) => [...prev, acc]);
            setCurrentUserId(acc.id);
            setOnboardingCompleted(false);
            showSnackbar('Hesabın oluşturuldu! Şimdi ölçülerini girebilirsin.');
          }}
          onResetPassword={(email, newHash) => {
            let found = false;
            setAccounts((prev) =>
              prev.map((a) => {
                if (a.email.toLowerCase() === email.toLowerCase()) {
                  found = true;
                  return { ...a, passwordHash: newHash };
                }
                return a;
              })
            );
            return found;
          }}
          onShowSnackbar={showSnackbar}
        />
        {snackbarMessage && (
          <View
            style={[styles.snackbar, { backgroundColor: colors.snackbarBg, bottom: 24 }]}
            pointerEvents="none"
          >
            <Text style={[styles.snackbarText, { color: colors.snackbarText }]}>
              {snackbarMessage}
            </Text>
          </View>
        )}
      </SafeAreaView>
    );
  }

  // 3. Sequential Onboarding Gate (Step 1: Measurements -> Step 2: Full-Body Photo)
  if (!onboardingCompleted) {
    return (
      <SafeAreaView
        style={[styles.safeArea, { backgroundColor: colors.bgApp }]}
        edges={['top', 'bottom', 'left', 'right']}
      >
        <StatusBar style={darkMode ? 'light' : 'dark'} backgroundColor={colors.bgApp} />
        <OnboardingScreen
          colors={colors}
          userName={currentUser.fullName}
          initialProfile={profile}
          initialPhotoUri={userPhotoUri}
          onComplete={(nextProfile, nextPhotoUri) => {
            setProfile(nextProfile);
            setUserPhotoUri(nextPhotoUri);
            setSelectedSize(getRecommendedSizeForProfile(currentProduct, nextProfile));
            setOnboardingCompleted(true);
            setActiveTab('discover');
            showSnackbar('Profilin hazır! Ürün linki veya ekran görüntüsüyle başlayabilirsin.');
          }}
          onLogout={handleLogout}
          onShowSnackbar={showSnackbar}
        />
        {snackbarMessage && (
          <View
            style={[styles.snackbar, { backgroundColor: colors.snackbarBg, bottom: 24 }]}
            pointerEvents="none"
          >
            <Text style={[styles.snackbarText, { color: colors.snackbarText }]}>
              {snackbarMessage}
            </Text>
          </View>
        )}
      </SafeAreaView>
    );
  }

  return (
    <SafeAreaView
      style={[styles.safeArea, { backgroundColor: colors.bgApp }]}
      edges={['top', 'bottom', 'left', 'right']}
    >
      <StatusBar style={darkMode ? 'light' : 'dark'} backgroundColor={colors.bgApp} />

      {/* Top App Bar */}
      <View
        style={[
          styles.topBar,
          {
            borderBottomColor: colors.borderSubtle,
            backgroundColor: colors.bgApp,
          },
        ]}
      >
        <View style={styles.brandRow}>
          <View style={[styles.logoBox, { backgroundColor: colors.primary }]}>
            <StyloLogoIcon size={20} color="#FFFFFF" />
          </View>
          <View>
            <Text style={[styles.brandTitle, { color: colors.textPrimary }]}>StyloAI</Text>
            <Text style={[styles.brandSubtitle, { color: colors.textMuted }]}>
              {SUBTITLES[activeTab]}
            </Text>
          </View>
        </View>

        <View style={styles.topActionsRow}>
          {/* Daily VTON Quota Pill */}
          <Pressable
            onPress={() => switchTab('cabin')}
            style={({ pressed }) => [
              styles.quotaPill,
              {
                backgroundColor: colors.primarySoft,
                transform: [{ scale: pressed ? 0.96 : 1 }],
              },
            ]}
            accessibilityRole="button"
            accessibilityLabel="Günlük Sanal Giydirme Hakkı"
          >
            <StarIcon size={13} color={colors.primaryOnSoft} />
            <Text style={[styles.quotaPillText, { color: colors.primaryOnSoft }]}>
              {quota.dailyRemaining}/{quota.dailyTotal} Günlük Hak
            </Text>
          </Pressable>

          {/* Dark Mode Toggle (48x48 WCAG AA touch target) */}
          <Pressable
            onPress={() => setDarkMode((prev) => !prev)}
            style={({ pressed }) => [
              styles.themeToggleBtn,
              { opacity: pressed ? 0.7 : 1 },
            ]}
            accessibilityRole="button"
            accessibilityLabel="Karanlık Temayı Aç veya Kapat"
          >
            {darkMode ? (
              <SunIcon size={20} color={colors.textPrimary} />
            ) : (
              <MoonIcon size={20} color={colors.textPrimary} />
            )}
          </Pressable>
        </View>
      </View>

      {/* Main Scrollable Content */}
      <ScrollView
        ref={scrollRef}
        style={styles.mainScroll}
        contentContainerStyle={styles.mainScrollContent}
        keyboardShouldPersistTaps="handled"
        showsVerticalScrollIndicator={false}
        scrollEnabled={!cabinTouchActive}
      >
        {activeTab === 'discover' && (
          <DiscoverScreen
            colors={colors}
            products={products}
            selectedProductId={selectedProductId}
            profile={profile}
            urlInput={urlInput}
            onChangeUrlInput={(text) => {
              setUrlInput(text);
              setAnalysisError(null);
              if (!text.trim()) {
                setSelectedCategoryOverride(null);
              }
            }}
            selectedCategoryOverride={selectedCategoryOverride}
            onChangeCategoryOverride={setSelectedCategoryOverride}
            customProductTitle={customProductTitle}
            onChangeCustomProductTitle={setCustomProductTitle}
            analysisError={analysisError}
            uploadedScreenshotName={uploadedScreenshotName}
            uploadedScreenshotUri={uploadedScreenshotUri}
            onPickScreenshot={handlePickScreenshot}
            onClearScreenshot={() => {
              setUploadedScreenshotName(null);
              setUploadedScreenshotUri(undefined);
            }}
            onPasteClipboard={handlePasteClipboard}
            onFillSampleLink={handleFillSampleLink}
            onStartAnalysis={handleStartAnalysis}
            onSelectProductAndOpenReport={handleSelectProductAndOpenReport}
          />
        )}

        {activeTab === 'report' && (
          <ReportScreen
            colors={colors}
            product={currentProduct}
            selectedSize={selectedSize}
            profile={profile}
            isSaved={savedIds.includes(currentProduct.id)}
            onSelectSize={setSelectedSize}
            onRecategorizeProduct={handleRecategorizeProduct}
            onOpenCabin={() => switchTab('cabin')}
            onToggleSaveWardrobe={handleToggleSaveWardrobe}
          />
        )}

        {activeTab === 'cabin' && (
          <CabinScreen
            colors={colors}
            product={currentProduct}
            products={products}
            selectedSize={selectedSize}
            quota={quota}
            sliderPct={baSliderPct}
            onChangeSliderPct={setBaSliderPct}
            placement={
              placements[currentProduct.id] || { dxPct: 0, dyPct: 0, scale: 1 }
            }
            onChangePlacement={(next) =>
              setPlacements((prev) => ({ ...prev, [currentProduct.id]: next }))
            }
            onResetPlacement={() => {
              setPlacements((prev) => ({
                ...prev,
                [currentProduct.id]: { dxPct: 0, dyPct: 0, scale: 1 },
              }));
              showSnackbar('Kıyafet hizalaması sıfırlandı.');
            }}
            onAttachProductImage={handleAttachProductImage}
            onPickUserPhoto={handlePickUserPhoto}
            onDragActiveChange={setCabinTouchActive}
            aiResultUri={vtonResults[currentProduct.id]?.uri || null}
            aiProviderName={vtonResults[currentProduct.id]?.provider || null}
            onClearAiResult={() => {
              setVtonResults((prev) => {
                const copy = { ...prev };
                delete copy[currentProduct.id];
                return copy;
              });
              showSnackbar('Manuel kırpma ve hizalama moduna dönüldü.');
            }}
            vtonQueueMessage={vtonQueueMessage}
            isGeneratingVton={isGeneratingVton}
            onStartVton={handleStartVton}
            onOpenReportAiModal={() => setActiveModal('reportAi')}
            onSelectCabinProduct={(id) => {
              setSelectedProductId(id);
              const prod = products.find((p) => p.id === id) || products[0];
              setSelectedSize(getRecommendedSizeForProfile(prod, profile));
            }}
            onShowSnackbar={showSnackbar}
            userPhotoUri={userPhotoUri}
          />
        )}

        {activeTab === 'wardrobe' && (
          <WardrobeScreen
            colors={colors}
            products={products}
            savedIds={savedIds}
            profile={profile}
            subTab={wardrobeSubTab}
            onChangeSubTab={setWardrobeSubTab}
            category={wardrobeCategory}
            onChangeCategory={setWardrobeCategory}
            compareA={compareA}
            compareB={compareB}
            onUpdateCompare={(slot, id) => {
              if (slot === 'A') setCompareA(id);
              else setCompareB(id);
            }}
            onOpenReport={handleSelectProductAndOpenReport}
          />
        )}

        {activeTab === 'profile' && (
          <ProfileScreen
            colors={colors}
            user={currentUser}
            profile={profile}
            onSaveProfile={handleSaveProfile}
            kvkkAiConsent={kvkkAiConsent}
            onToggleKvkkConsent={() => {
              setKvkkAiConsent((prev) => {
                const next = !prev;
                showSnackbar(
                  next
                    ? 'AI işleme açık rızası etkinleştirildi.'
                    : 'AI işleme açık rızası geri çekildi.'
                );
                return next;
              });
            }}
            onOpenDeleteAccountModal={() => setActiveModal('deleteAccount')}
            onLogout={handleLogout}
            onRestartOnboarding={() => setOnboardingCompleted(false)}
            userPhotoUri={userPhotoUri}
            onPickUserPhoto={handlePickUserPhoto}
            onTakeUserPhoto={handleTakeUserPhoto}
            onClearUserPhoto={() => {
              setUserPhotoUri(null);
              setVtonResults({});
              showSnackbar('Varsayılan stüdyo modeline dönüldü.');
            }}
            apiBaseUrl={apiBaseUrl}
            onChangeApiBaseUrl={setApiBaseUrl}
            hfToken={hfToken}
            onChangeHfToken={setHfToken}
            falApiKey={falApiKey}
            onChangeFalApiKey={setFalApiKey}
            onShowSnackbar={showSnackbar}
          />
        )}
      </ScrollView>

      {/* Material 3 Bottom Navigation Bar (5 Tabs) */}
      <View
        style={[
          styles.bottomNav,
          {
            backgroundColor: colors.bgSurface,
            borderTopColor: colors.borderSubtle,
          },
        ]}
        accessibilityRole="tablist"
      >
        {navItems.map((item) => {
          const isActive = activeTab === item.key;
          const iconColor = isActive ? colors.primaryOnSoft : colors.textMuted;
          return (
            <Pressable
              key={item.key}
              onPress={() => switchTab(item.key)}
              style={styles.navBtn}
              accessibilityRole="tab"
              accessibilityState={{ selected: isActive }}
              accessibilityLabel={item.label}
            >
              <View
                style={[
                  styles.navPill,
                  {
                    backgroundColor: isActive ? colors.navPill : 'transparent',
                  },
                ]}
              >
                {item.renderIcon(iconColor)}
              </View>
              <Text
                style={[
                  styles.navLabel,
                  { color: isActive ? colors.textPrimary : colors.textMuted },
                ]}
              >
                {item.label}
              </Text>
            </Pressable>
          );
        })}
      </View>

      {/* Step-by-Step Analysis Loading Overlay */}
      <Modal visible={analysisStep > 0} transparent animationType="fade">
        <View style={styles.overlayBackdrop}>
          <View
            style={[
              styles.analysisModalCard,
              {
                backgroundColor: colors.bgSurface,
                borderColor: colors.borderSubtle,
              },
            ]}
          >
            <View
              style={[
                styles.spinnerBadge,
                { backgroundColor: colors.primarySoft },
              ]}
            >
              <ActivityIndicator size="large" color={colors.primaryOnSoft} />
            </View>
            <Text style={[styles.analysisTitle, { color: colors.textPrimary }]}>
              Ürün Çözümleniyor
            </Text>
            <Text style={[styles.analysisSub, { color: colors.textMuted }]}>
              Deterministik kural motoru çalışıyor...
            </Text>

            <View style={styles.stepsList}>
              {[
                { step: 1, text: 'Görsel optimize ediliyor (1024px)' },
                { step: 2, text: 'Kumaş, kesim & beden tablosu çıkarılıyor' },
                { step: 3, text: 'Deterministik beden eşleştiriliyor' },
              ].map((s) => {
                const reached = analysisStep >= s.step;
                return (
                  <View
                    key={s.step}
                    style={[styles.stepRow, { opacity: reached ? 1 : 0.38 }]}
                  >
                    <View
                      style={[
                        styles.stepCircle,
                        { backgroundColor: colors.primarySoft },
                      ]}
                    >
                      <Text
                        style={[
                          styles.stepCircleText,
                          { color: colors.primaryOnSoft },
                        ]}
                      >
                        {s.step}
                      </Text>
                    </View>
                    <Text
                      style={[
                        styles.stepText,
                        {
                          color: colors.textPrimary,
                          fontWeight: reached ? '700' : '400',
                        },
                      ]}
                    >
                      {s.text}
                    </Text>
                  </View>
                );
              })}
            </View>
          </View>
        </View>
      </Modal>

      {/* AI Content Report & Account Deletion Modal */}
      <Modal
        visible={activeModal !== null}
        transparent
        animationType="fade"
        onRequestClose={() => setActiveModal(null)}
      >
        <Pressable
          style={styles.overlayBackdrop}
          onPress={() => setActiveModal(null)}
        >
          <Pressable
            onPress={() => undefined}
            style={[
              styles.dialogCard,
              {
                backgroundColor: colors.bgSurface,
                borderColor: colors.borderSubtle,
              },
            ]}
          >
            {activeModal === 'reportAi' ? (
              <>
                <Text style={[styles.dialogTitle, { color: colors.textPrimary }]}>
                  Yapay Zekâ İçeriği Bildir
                </Text>
                <Text style={[styles.dialogBody, { color: colors.textSecondary }]}>
                  Sanal giydirme sonucunda görsel bir hata veya uygunsuz bir çıktı fark
                  ettiysen bize bildirebilirsin.
                </Text>
                <View style={styles.reasonList}>
                  {AI_REPORT_REASONS.map((reason) => (
                    <Pressable
                      key={reason}
                      onPress={() => {
                        setActiveModal(null);
                        showSnackbar(`Bildirimin alındı: "${reason}"`);
                      }}
                      style={[
                        styles.reasonOption,
                        {
                          backgroundColor: colors.bgSurfaceAlt,
                          borderColor: colors.borderSubtle,
                        },
                      ]}
                    >
                      <Text
                        style={[
                          styles.reasonOptionText,
                          { color: colors.textPrimary },
                        ]}
                      >
                        {reason}
                      </Text>
                    </Pressable>
                  ))}
                </View>
                <Pressable
                  onPress={() => setActiveModal(null)}
                  style={styles.cancelFullBtn}
                >
                  <Text style={[styles.cancelText, { color: colors.textMuted }]}>
                    Vazgeç
                  </Text>
                </Pressable>
              </>
            ) : (
              <>
                <View
                  style={[
                    styles.dangerIconBox,
                    { backgroundColor: colors.dangerSoft },
                  ]}
                >
                  <AlertTriangleIcon size={24} color={colors.danger} />
                </View>
                <Text style={[styles.dialogTitle, { color: colors.textPrimary }]}>
                  Hesabı Kalıcı Olarak Sil?
                </Text>
                <Text style={[styles.dialogBody, { color: colors.textSecondary }]}>
                  KVKK kapsamında tüm vücut ölçülerin, özel depolamadaki tam boy
                  fotoğrafın ve sanal giydirme geçmişin geri döndürülemez şekilde
                  silinecektir.
                </Text>
                <View style={styles.dialogActionsRow}>
                  <Pressable
                    onPress={() => setActiveModal(null)}
                    style={[
                      styles.dialogSecondaryBtn,
                      { borderColor: colors.borderSubtle },
                    ]}
                  >
                    <Text
                      style={[
                        styles.dialogSecondaryText,
                        { color: colors.textPrimary },
                      ]}
                    >
                      Vazgeç
                    </Text>
                  </Pressable>
                  <Pressable
                    onPress={handleConfirmDeleteAccount}
                    style={[
                      styles.dialogDangerBtn,
                      { backgroundColor: colors.danger },
                    ]}
                  >
                    <Text style={styles.dialogDangerText}>Kalıcı Sil</Text>
                  </Pressable>
                </View>
              </>
            )}
          </Pressable>
        </Pressable>
      </Modal>

      {/* Snackbar Notification */}
      {snackbarMessage && (
        <View
          style={[styles.snackbar, { backgroundColor: colors.snackbarBg }]}
          pointerEvents="none"
        >
          <Text style={[styles.snackbarText, { color: colors.snackbarText }]}>
            {snackbarMessage}
          </Text>
        </View>
      )}
    </SafeAreaView>
  );
}

export default function App() {
  return (
    <SafeAreaProvider>
      <StyloAppContent />
    </SafeAreaProvider>
  );
}

const styles = StyleSheet.create({
  safeArea: {
    flex: 1,
  },
  topBar: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    paddingHorizontal: 16,
    paddingVertical: 8,
    borderBottomWidth: 1,
  },
  brandRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 10,
  },
  logoBox: {
    width: 36,
    height: 36,
    borderRadius: 12,
    alignItems: 'center',
    justifyContent: 'center',
  },
  brandTitle: {
    fontSize: 16,
    fontWeight: '800',
    letterSpacing: -0.3,
  },
  brandSubtitle: {
    fontSize: 11,
    fontWeight: '500',
  },
  topActionsRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 6,
  },
  quotaPill: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 5,
    paddingHorizontal: 10,
    paddingVertical: 6,
    borderRadius: 999,
  },
  quotaPillText: {
    fontSize: 11,
    fontWeight: '700',
  },
  themeToggleBtn: {
    width: 48,
    height: 48,
    borderRadius: 24,
    alignItems: 'center',
    justifyContent: 'center',
  },
  mainScroll: {
    flex: 1,
  },
  mainScrollContent: {
    paddingHorizontal: 16,
    paddingTop: 16,
    paddingBottom: 28,
  },
  bottomNav: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-around',
    paddingTop: 8,
    paddingBottom: 10,
    paddingHorizontal: 4,
    borderTopWidth: 1,
  },
  navBtn: {
    flex: 1,
    minHeight: 52,
    alignItems: 'center',
    justifyContent: 'center',
    gap: 4,
  },
  navPill: {
    width: 56,
    height: 32,
    borderRadius: 16,
    alignItems: 'center',
    justifyContent: 'center',
  },
  navLabel: {
    fontSize: 11,
    fontWeight: '700',
  },
  overlayBackdrop: {
    flex: 1,
    backgroundColor: 'rgba(17, 24, 20, 0.78)',
    alignItems: 'center',
    justifyContent: 'center',
    padding: 20,
  },
  analysisModalCard: {
    width: '100%',
    maxWidth: 320,
    borderRadius: 24,
    padding: 24,
    borderWidth: 1,
    alignItems: 'center',
  },
  spinnerBadge: {
    width: 64,
    height: 64,
    borderRadius: 18,
    alignItems: 'center',
    justifyContent: 'center',
    marginBottom: 14,
  },
  analysisTitle: {
    fontSize: 16,
    fontWeight: '700',
    marginBottom: 4,
  },
  analysisSub: {
    fontSize: 12,
    marginBottom: 18,
  },
  stepsList: {
    width: '100%',
    gap: 12,
  },
  stepRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 10,
  },
  stepCircle: {
    width: 22,
    height: 22,
    borderRadius: 11,
    alignItems: 'center',
    justifyContent: 'center',
  },
  stepCircleText: {
    fontSize: 10,
    fontWeight: '800',
  },
  stepText: {
    flex: 1,
    fontSize: 12,
  },
  dialogCard: {
    width: '100%',
    maxWidth: 330,
    borderRadius: 24,
    padding: 20,
    borderWidth: 1,
  },
  dialogTitle: {
    fontSize: 16,
    fontWeight: '700',
    marginBottom: 6,
  },
  dialogBody: {
    fontSize: 12,
    lineHeight: 18,
    marginBottom: 16,
  },
  reasonList: {
    gap: 8,
    marginBottom: 12,
  },
  reasonOption: {
    paddingHorizontal: 14,
    paddingVertical: 11,
    borderRadius: 12,
    borderWidth: 1,
  },
  reasonOptionText: {
    fontSize: 12,
    fontWeight: '600',
  },
  cancelFullBtn: {
    minHeight: 44,
    alignItems: 'center',
    justifyContent: 'center',
  },
  cancelText: {
    fontSize: 12,
    fontWeight: '700',
  },
  dangerIconBox: {
    width: 48,
    height: 48,
    borderRadius: 16,
    alignItems: 'center',
    justifyContent: 'center',
    marginBottom: 12,
  },
  dialogActionsRow: {
    flexDirection: 'row',
    gap: 10,
  },
  dialogSecondaryBtn: {
    flex: 1,
    minHeight: 48,
    borderRadius: 12,
    borderWidth: 1,
    alignItems: 'center',
    justifyContent: 'center',
  },
  dialogSecondaryText: {
    fontSize: 12,
    fontWeight: '700',
  },
  dialogDangerBtn: {
    flex: 1,
    minHeight: 48,
    borderRadius: 12,
    alignItems: 'center',
    justifyContent: 'center',
  },
  dialogDangerText: {
    color: '#FFFFFF',
    fontSize: 12,
    fontWeight: '700',
  },
  snackbar: {
    position: 'absolute',
    left: 16,
    right: 16,
    bottom: 84,
    borderRadius: 16,
    paddingHorizontal: 16,
    paddingVertical: 12,
    elevation: 6,
    shadowColor: '#000000',
    shadowOffset: { width: 0, height: 4 },
    shadowOpacity: 0.25,
    shadowRadius: 8,
  },
  snackbarText: {
    fontSize: 12,
    fontWeight: '600',
  },
});
