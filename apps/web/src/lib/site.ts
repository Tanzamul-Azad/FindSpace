import 'server-only';
import type { Locale } from '@findspace/i18n/locales';
import { pageLinks } from './public-pages';

/** Who designed and built the site: the credit in the footer, on the about page and in its metadata. */
export const developer = { name: 'Tanzamul Azad', url: 'https://tanzamul.dev' };

/** The public address of the site, for absolute links (sitemap, robots). See .env.example. */
export function siteUrl(): string {
  return (process.env.SITE_URL ?? 'http://localhost:3000').replace(/\/$/, '');
}

/** Before launch the database holds example places, and the footer says so. See .env.example. */
export const isPreview = () => process.env.SITE_STAGE !== 'live';

/** Use the configured origin even for pages rendered at build time. */
export const alternates = (locale: Locale, path: string) => pageLinks(siteUrl(), locale, path);
