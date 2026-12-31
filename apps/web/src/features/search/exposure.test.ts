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

it('pauses a full browser history until a slot expires without dropping active limits', () => {
  const now = 24 * 3600000;
  let entries = Array.from({ length: 100 }, (_, i) => ({ id: String(i), at: now - i }));
  const storage = {
    getItem: () => JSON.stringify(entries),
    setItem: (_: string, data: string) => {
      entries = JSON.parse(data);
    },
  };
  expect(reserveExposure(['new'], now, storage)).toBeUndefined();
  expect(entries[0]?.id).toBe('0');
  entries[99]!.at = 0;
  expect(reserveExposure(['0', 'new'], now, storage)).toBe('new');
  expect(entries).toHaveLength(100);
  expect(entries.some(({ id }) => id === '99')).toBe(false);
});
