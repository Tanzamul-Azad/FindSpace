import { expect, it } from 'vitest';
import site from '@findspace/i18n/messages/site.en';
import core from '@findspace/i18n/messages/en';
import { receipt } from './receipt';

const t = { ...site, ...core };
const charges = { rent: 9000, serviceCharge: 700, utilitiesEstimate: 300, advanceMonths: 2 };
it('counts the first month once and advances rent only', () => {
  const bill = receipt(charges, 'en', t);
  expect(bill.monthly).toBe('৳10,000');
  expect(bill.due).toBe('৳28,000');
  expect(bill.upfrontLines[1][1]).toBe('৳18,000');
});
it('distinguishes unknown amounts, lower bounds and zero', () => {
  expect(receipt({ ...charges, advanceMonths: null }, 'en', t).due).toBe(t.detail.cost.unknown);
  expect(receipt({ ...charges, advanceMonths: 0 }, 'en', t).due).toBe('৳10,000');
  const partial = receipt({ ...charges, utilitiesEstimate: null }, 'en', t);
  expect(partial.partial).toBe(true);
  expect(partial.due).toContain('27,700');
  expect(partial.monthlyLines[2][1]).toBe(t.detail.cost.unknown);
});
