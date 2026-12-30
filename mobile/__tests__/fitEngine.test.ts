import { INITIAL_PRODUCTS } from '../src/data/products';
import {
  getAdjustedScore,
  getRecommendedSizeForProfile,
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
});
