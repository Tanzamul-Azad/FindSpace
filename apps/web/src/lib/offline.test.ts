import { it, expect } from 'vitest';
import { currentCopies } from './offline';

const now = Date.UTC(2026, 11, 27);
const home = { id: 's-100', title: 'Room', price: 'BDT 6,000', at: now };
it('keeps only public snapshot fields, rejects forged paths, and expires after seven days', () => {
  const input = [
    { ...home, phone: 'omitted', owner: 'omitted' },
    { ...home, price: 'older' },
    null,
    { ...home, id: '../me' },
    { ...home, at: now + 1 },
    { ...home, at: now - 7 * 86400000 },
  ];
  expect(currentCopies(JSON.stringify(input), now)).toEqual([home]);
  expect(currentCopies('{', now)).toEqual([]);
  expect(currentCopies(null, now)).toEqual([]);
});
it('limits offline browsing to the newest twelve user selections', () => {
  const many = Array.from({ length: 15 }, (_, i) => ({ ...home, id: 's-' + i }));
  expect(currentCopies(JSON.stringify(many), now)).toEqual(many.slice(0, 12));
});
