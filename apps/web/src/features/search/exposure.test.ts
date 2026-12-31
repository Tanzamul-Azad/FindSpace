import { expect, it } from 'vitest';
import { reserveExposure } from './exposure';
it('limits a listing, rotates alternatives and forgets old exposures', () => {
  let data = '[]';
  const take = (hour: number, ...ids: string[]) =>
    reserveExposure(ids, hour * 3600000, {
      getItem: () => data,
      setItem: (_, next) => {
        data = next;
      },
    });
  expect(take(0, 'a')).toBe('a');
  expect(take(1, 'a', 'b')).toBe('b');
  expect(take(2, 'a')).toBe('a');
  expect(take(4, 'a')).toBe('a');
  expect(take(23, 'a')).toBeUndefined();
  expect(take(24, 'a')).toBe('a');
});
