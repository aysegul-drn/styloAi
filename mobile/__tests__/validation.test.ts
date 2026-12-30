import {
  isValidEmail,
  localHashPassword,
  parseAndValidateMeasurements,
  validatePassword,
} from '../src/utils/validation';

describe('Auth & Measurement Validation', () => {
  it('validates email addresses accurately', () => {
    expect(isValidEmail('ayse@styloai.com')).toBe(true);
    expect(isValidEmail('  semina.k@test.com.tr ')).toBe(true);
    expect(isValidEmail('gecersiz-eposta')).toBe(false);
    expect(isValidEmail('')).toBe(false);
  });

  it('enforces minimum password length and deterministic local hash', () => {
    expect(validatePassword('12345')).toBeTruthy();
    expect(validatePassword('guclu123')).toBeNull();
    expect(localHashPassword('abc123')).toBe(localHashPassword('abc123'));
    expect(localHashPassword('abc123')).not.toBe(localHashPassword('xyz789'));
  });

  it('validates body measurements and accepts comma decimals', () => {
    const ok = parseAndValidateMeasurements(
      {
        height: '168',
        chest: '90,5',
        waist: '72',
        hip: '98',
        shoulder: '40',
      },
      'Normal'
    );
    expect(ok.valid).toBe(true);
    expect(ok.profile?.chest).toBe(91);

    const bad = parseAndValidateMeasurements(
      {
        height: '50',
        chest: '90',
        waist: '72',
        hip: '98',
        shoulder: '40',
      },
      'Normal'
    );
    expect(bad.valid).toBe(false);
    expect(bad.error).toContain('Boy');
  });
});
