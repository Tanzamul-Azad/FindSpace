import { expect, it } from 'vitest';
import { canonicalSearch, pageLinks, publicPaths } from './public-pages';

it('canonicalizes curated searches without copying personal or tracking parameters', () => {
  expect(canonicalSearch({ area: 'rampura', max: '15000', save: 's-101' })).toBe(
    '/search?area=rampura',
  );
  expect(canonicalSearch({ type: 'room', shown: '60' })).toBe('/search?type=room');
  expect(canonicalSearch({ area: ['rampura', 'banasree'], q: 'private' })).toBe('/search');
  expect(canonicalSearch({ area: 'not-an-area', type: 'unknown' })).toBe('/search');
});

it('provides reciprocal language links for all public sitemap routes', () => {
  expect(new Set(publicPaths).size).toBe(publicPaths.length);
  expect(publicPaths).toContain('/advertise');
  for (const path of publicPaths) {
    const en = pageLinks('https://example.test', 'en', path);
    const bn = pageLinks('https://example.test', 'bn', path);
    expect(en.languages).toEqual(bn.languages);
    expect(en.canonical).toBe(bn.languages.en);
    expect(bn.canonical).toBe(en.languages.bn);
    expect(path).not.toMatch(/^\/(me|messages|host|admin|signin|signup|confirm)\b/);
  }
});
