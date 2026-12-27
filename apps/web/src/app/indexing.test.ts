import { afterEach, expect, it, vi } from 'vitest';
import sitemap from './sitemap';
import robots from './robots';
import { publicPaths } from '@/lib/public-pages';

const { get } = vi.hoisted(() => ({ get: vi.fn() }));
vi.mock('next/server', () => ({ connection: async () => undefined }));
vi.mock('next/cache', () => ({ cacheLife: () => undefined }));
vi.mock('@/lib/server-api', () => ({ serverGet: get }));

afterEach(() => {
  vi.unstubAllEnvs();
  get.mockReset();
});

it('does not advertise sample inventory or read the API in preview', async () => {
  vi.stubEnv('SITE_STAGE', 'preview');
  expect(await robots()).toEqual({ rules: { userAgent: '*', disallow: '/' } });
  expect(await sitemap()).toEqual([]);
  expect(get).not.toHaveBeenCalled();
});

it('publishes bilingual public links and excludes samples and private pages at launch', async () => {
  vi.stubEnv('SITE_STAGE', 'live');
  vi.stubEnv('SITE_URL', 'https://example.test/');
  const confirmedAt = '2026-12-10T00:00:00Z';
  get.mockResolvedValue({
    total: 2,
    results: [
      { id: 's-101', confirmedAt },
      { id: 'test-42', confirmedAt },
    ],
  });
  const entries = await sitemap();
  expect(entries).toHaveLength(2 * (publicPaths.length + 1));
  expect(entries.map((entry) => entry.url)).not.toContain('https://example.test/en/listing/s-101');
  expect(entries.at(-1)?.alternates?.languages).toEqual({
    en: 'https://example.test/en/listing/test-42',
    bn: 'https://example.test/bn/listing/test-42',
  });
  const config = await robots();
  expect(config.sitemap).toBe('https://example.test/sitemap.xml');
  expect(config.rules).toMatchObject({
    disallow: expect.arrayContaining(['/*/me', '/*/messages', '/*/host', '/*/admin']),
  });
});
