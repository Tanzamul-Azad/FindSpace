import { areaIds, categories } from '@findspace/contracts';
import type { Locale } from '@findspace/i18n/locales';

export const publicPaths = [
  '',
  '/search',
  '/safety',
  '/about',
  '/help',
  '/terms',
  '/privacy',
  '/list',
  '/advertise',
  ...areaIds.map((area) => `/search?area=${area}`),
  ...categories.map((type) => `/search?type=${type}`),
];

/** Only single, known area or category searches have dedicated sitemap entries. */
export function canonicalSearch(params: Record<string, string | string[] | undefined>) {
  const area = areaIds.find((value) => value === params.area);
  const category = categories.find((value) => value === params.type);
  if (area) return `/search?area=${area}`;
  return category ? `/search?type=${category}` : '/search';
}

export function pageLinks(base: string, locale: Locale, path: string) {
  const languages = { bn: base + '/bn' + path, en: base + '/en' + path };
  return { canonical: languages[locale], languages };
}
