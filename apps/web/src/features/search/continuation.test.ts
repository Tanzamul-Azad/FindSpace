import { beforeEach, expect, it, vi } from 'vitest';
import { searchListings } from './data';

const { get } = vi.hoisted(() => ({ get: vi.fn() }));
vi.mock('@/lib/server-api', () => ({ serverGet: get }));

const query = { type: [], area: [], has: [], sort: 'fresh' as const };
beforeEach(() => {
  get.mockReset();
});

it('passes the API cursor, keeps filters and deduplicates a repriced listing', async () => {
  get
    .mockResolvedValueOnce({
      total: 122,
      results: [{ id: 'a' }, { id: 'b' }],
      nextCursor: 'key:1',
      hiddenByUnknown: 0,
    })
    .mockResolvedValueOnce({
      total: 120,
      results: [{ id: 'b' }, { id: 'c' }],
      nextCursor: null,
      hiddenByUnknown: 1,
    });
  const result = await searchListings({ ...query, sort: 'price', shown: 120 });
  const url = new URL(get.mock.calls[1]?.[0], 'https://example.test');
  expect(url.searchParams.get('after')).toBe('key:1');
  expect(url.searchParams.has('offset')).toBe(false);
  expect(url.searchParams.get('sort')).toBe('price');
  expect(url.searchParams.get('limit')).toBe('20');
  expect(result.listings.map(({ id }) => id)).toEqual(['a', 'b', 'c']);
  expect(result.total).toBe(120);
  expect(result.hidden).toBe(1);
});

it('recovers from an expired deep link without unbounded retries', async () => {
  get
    .mockResolvedValueOnce({ total: 7, results: [], nextCursor: null })
    .mockResolvedValueOnce({ total: 7, results: [{ id: 'last' }], nextCursor: null });
  const result = await searchListings({ ...query, shown: 999999 });
  expect(result.listings[0]?.id).toBe('last');
  expect(get).toHaveBeenCalledTimes(2);
});

it('anchors expired deep links at the last window of a large result set', async () => {
  get
    .mockResolvedValueOnce({ total: 310, results: [], nextCursor: null })
    .mockResolvedValueOnce({ total: 310, results: [{ id: 'last' }], nextCursor: null });
  await searchListings({ ...query, shown: 1000 });
  const url = new URL(get.mock.calls[1]?.[0], 'https://example.test');
  expect(url.searchParams.get('offset')).toBe('70');
  expect(get).toHaveBeenCalledTimes(2);
});
