import type { MetadataRoute } from 'next';
import { cacheLife } from 'next/cache';
import { connection } from 'next/server';
import { SearchResult } from '@findspace/contracts';
import { locales } from '@findspace/i18n/locales';
import { serverGet } from '@/lib/server-api';
import { pageLinks, publicPaths } from '@/lib/public-pages';
import { siteUrl, isPreview } from '@/lib/site';

const PAGE = 100;

/** Every place search shows now, kept for an hour. */
async function listedIds(): Promise<{ id: string; confirmedAt: string }[]> {
  'use cache';
  cacheLife('hours');
  const found: { id: string; confirmedAt: string }[] = [];
  for (let offset = 0; ; offset += PAGE) {
    const page = await serverGet(`/v1/listings?limit=${PAGE}&offset=${offset}`, SearchResult);
    found.push(
      ...page.results
        .filter(({ id }) => !id.startsWith('s-'))
        .map(({ id, confirmedAt }) => ({ id, confirmedAt })),
    );
    if (offset + PAGE >= page.total) return found;
  }
}

/** Every public page in both languages, and every place search shows now. */
export default async function sitemap(): Promise<MetadataRoute.Sitemap> {
  // Not while building: the production image is built where no API can be reached.
  await connection();
  if (isPreview()) return [];
  const base = siteUrl();
  const entries = (path: string, lastModified?: string) =>
    locales.map((lang) => {
      const { canonical, languages } = pageLinks(base, lang, path);
      return { url: canonical, alternates: { languages }, ...(lastModified && { lastModified }) };
    });
  const pages = publicPaths.flatMap((path) => entries(path));
  const listings = (await listedIds()).flatMap(({ id, confirmedAt }) =>
    entries(`/listing/${encodeURIComponent(id)}`, confirmedAt),
  );
  return [...pages, ...listings];
}
