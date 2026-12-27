import { expect, it } from 'vitest';
import { estimate } from './budget';
const base = { rent: 6000, serviceCharge: 500, utilitiesEstimate: null, advanceMonths: 2 };

it('only fills missing fields and keeps personal figures separate', () => {
  expect(
    estimate(base, {
      budget: '৭,০০০',
      utilitiesEstimate: '৮০০',
      advanceMonths: '0',
      serviceCharge: '100',
    }),
  ).toMatchObject({ monthly: 7300, moveIn: 19300, difference: -300, monthlyIsPartial: false });
  expect(base.utilitiesEstimate).toBeNull();
});
it('keeps blank amounts unknown and distinguishes a zero advance or bill', () => {
  const missing = { ...base, advanceMonths: null };
  expect(estimate(missing, {})).toMatchObject({
    moveIn: null,
    monthlyIsPartial: true,
    difference: null,
  });
  expect(
    estimate(missing, { advanceMonths: '০', utilitiesEstimate: '0', budget: '6500' }),
  ).toMatchObject({ moveIn: 6500, monthlyIsPartial: false, difference: 0 });
});
it.each(['১,২৫,০০০', '125,000', '125000'])('accepts a grouped budget %s', (budget) => {
  expect(estimate(base, { budget })).toMatchObject({ difference: 118500 });
});
it.each(['1e4', '-1', '1,5', '120.5', '12,345,67', 'NaN', '1000000000'])(
  'rejects invalid or excessive amounts %s',
  (budget) => {
    expect(estimate(base, { budget }).invalid?.budget).toBe(true);
  },
);
it('limits advances to the same range as the listing form', () => {
  expect(
    estimate({ ...base, advanceMonths: null }, { advanceMonths: '১০০' }).invalid?.advanceMonths,
  ).toBe(true);
});
