import { expect, it } from 'vitest';
import { todayInDhaka, validAvailability } from './availability';

it('changes the minimum day at midnight in Dhaka', () => {
  expect(todayInDhaka(new Date('2027-01-31T17:59:59Z'))).toBe('2027-01-31');
  expect(todayInDhaka(new Date('2027-01-31T18:00:00Z'))).toBe('2027-02-01');
});

it('rejects stale, missing and malformed dates and accepts real leap days', () => {
  for (const day of ['', '2026-12-31', '2027-02-29', '2028-13-03', 'not a date']) {
    expect(validAvailability(day, '2027-01-01')).toBe(false);
  }
  expect(validAvailability('2027-01-01', '2027-01-01')).toBe(true);
  expect(validAvailability('2028-02-29', '2027-01-01')).toBe(true);
});
