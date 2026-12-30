import { BodyProfile } from '../types/stylo';

export const MEASUREMENT_RANGES = {
  height: { label: 'Boy', min: 120, max: 230 },
  chest: { label: 'Göğüs', min: 55, max: 180 },
  waist: { label: 'Bel', min: 45, max: 170 },
  hip: { label: 'Basen', min: 60, max: 190 },
  shoulder: { label: 'Omuz', min: 28, max: 70 },
} as const;

export function isValidEmail(email: string): boolean {
  const cleaned = email.trim();
  return /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(cleaned);
}

export function validatePassword(password: string): string | null {
  if (!password || password.length < 6) {
    return 'Şifre en az 6 karakter olmalıdır.';
  }
  return null;
}

/**
 * Lightweight local deterministic password hash for offline demo storage.
 * Note: Real server-side authentication on FastAPI uses Argon2id.
 */
export function localHashPassword(password: string): string {
  let h1 = 0xdeadbeef ^ password.length;
  let h2 = 0x41c6ce57 ^ password.length;
  for (let i = 0; i < password.length; i++) {
    const ch = password.charCodeAt(i);
    h1 = Math.imul(h1 ^ ch, 2654435761);
    h2 = Math.imul(h2 ^ ch, 1597334677);
  }
  h1 = Math.imul(h1 ^ (h1 >>> 16), 2246822507) ^ Math.imul(h2 ^ (h2 >>> 13), 3266489909);
  h2 = Math.imul(h2 ^ (h2 >>> 16), 2246822507) ^ Math.imul(h1 ^ (h1 >>> 13), 3266489909);
  return `local_${(h2 >>> 0).toString(16)}${(h1 >>> 0).toString(16)}`;
}

export interface MeasurementValidationResult {
  valid: boolean;
  error: string | null;
  profile: BodyProfile | null;
}

export function parseAndValidateMeasurements(
  raw: {
    height: string;
    chest: string;
    waist: string;
    hip: string;
    shoulder: string;
  },
  fitPref: BodyProfile['fitPref']
): MeasurementValidationResult {
  const parsed: Record<keyof typeof MEASUREMENT_RANGES, number> = {
    height: Number(raw.height.replace(',', '.').trim()),
    chest: Number(raw.chest.replace(',', '.').trim()),
    waist: Number(raw.waist.replace(',', '.').trim()),
    hip: Number(raw.hip.replace(',', '.').trim()),
    shoulder: Number(raw.shoulder.replace(',', '.').trim()),
  };

  for (const key of Object.keys(MEASUREMENT_RANGES) as (keyof typeof MEASUREMENT_RANGES)[]) {
    const spec = MEASUREMENT_RANGES[key];
    const value = parsed[key];
    if (!Number.isFinite(value) || value <= 0) {
      return {
        valid: false,
        error: `${spec.label} ölçüsünü geçerli bir sayı olarak girin.`,
        profile: null,
      };
    }
    if (value < spec.min || value > spec.max) {
      return {
        valid: false,
        error: `${spec.label} ölçüsü ${spec.min}–${spec.max} cm aralığında olmalıdır.`,
        profile: null,
      };
    }
  }

  return {
    valid: true,
    error: null,
    profile: {
      height: Math.round(parsed.height),
      chest: Math.round(parsed.chest),
      waist: Math.round(parsed.waist),
      hip: Math.round(parsed.hip),
      shoulder: Math.round(parsed.shoulder),
      fitPref,
    },
  };
}
