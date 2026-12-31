export type TabKey = 'discover' | 'report' | 'cabin' | 'wardrobe' | 'profile';
export type SizeKey = 'S' | 'M' | 'L';
export type FitPreference = 'Dar' | 'Normal' | 'Rahat';
export type WardrobeSubTab = 'items' | 'compare';
export type WardrobeCategory = 'Tümü' | 'Üst Giyim' | 'Alt Giyim' | 'Dış Giyim' | 'Elbise';
export type GarmentShape = 'dress' | 'coat' | 'jeans' | 'blazer';
export type RegionTone = 'good' | 'warn' | 'neutral';

export interface RegionFit {
  name: string;
  status: string;
  pct: number;
  tone: RegionTone;
}

export interface SizeDetail {
  score: number;
  label: string;
  summary: string;
  regions: RegionFit[];
}

export interface ComplementItem {
  name: string;
  store: string;
  price: string;
  hsl: string;
  swatch: string;
  url?: string;
}

export type GarmentMaskStyle = 'natural' | 'soft' | 'full';

export interface GarmentPlacement {
  /** Horizontal offset as percentage of canvas width (-45 to +45) */
  dxPct: number;
  /** Vertical offset as percentage of canvas height (-45 to +45) */
  dyPct: number;
  /** Uniform scale multiplier (0.35 to 2.2) */
  scale: number;
  /** Optional independent horizontal stretch multiplier (0.65 to 1.45) */
  scaleX?: number;
  /** Optional independent vertical stretch multiplier (0.65 to 1.45) */
  scaleY?: number;
  /** Rotation in degrees (-25 to +25) to match body/shoulder angle */
  rotateDeg?: number;
  /** Blend opacity (0.45 to 1.0) */
  opacity?: number;
  /** Visual edge framing for natural fit */
  maskStyle?: GarmentMaskStyle;
  /** Non-destructive garment crop percentages (0 to 42) */
  cropTopPct?: number;
  cropBottomPct?: number;
  cropLeftPct?: number;
  cropRightPct?: number;
}

export interface Product {
  id: string;
  name: string;
  marketplace: string;
  category: Exclude<WardrobeCategory, 'Tümü'>;
  shape: GarmentShape;
  price: string;
  fabric: string;
  stretch: string;
  fitType: string;
  colorHex: string;
  accentHex: string;
  recommendedSize: SizeKey;
  sourceUrl?: string;
  screenshotUri?: string;
  imageUri?: string;
  warnings: string[];
  sizes: Record<SizeKey, SizeDetail>;
  complements: ComplementItem[];
  combinability: string;
}

export interface BodyProfile {
  height: number;
  chest: number;
  waist: number;
  hip: number;
  shoulder: number;
  fitPref: FitPreference;
}

export interface QuotaState {
  dailyRemaining: number;
  dailyTotal: number;
  monthlyRemaining: number;
  monthlyTotal: number;
}

export interface UserAccount {
  id: string;
  fullName: string;
  email: string;
  passwordHash: string;
  ageConfirmed: boolean;
  kvkkAccepted: boolean;
  createdAt: string;
}

export type AuthMode = 'login' | 'register' | 'forgot';
export type OnboardingStep = 1 | 2;

