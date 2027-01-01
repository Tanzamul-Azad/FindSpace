import type { MetadataRoute } from 'next';
import site from '@findspace/i18n/messages/site.en';
import bangla from '@findspace/i18n/messages/site.bn';
import en from '@findspace/i18n/messages/en';
import landing from '@findspace/i18n/messages/landing.en';

/** Install details for phones ("Add to home screen"). English is the default language (ADR 0006). */
export default function manifest(): MetadataRoute.Manifest {
  return {
    name: en.common.brand,
    short_name: en.common.brand,
    description: landing.landing.metaDescription,
    id: '/en',
    start_url: '/en',
    scope: '/',
    lang: 'en',
    categories: ['lifestyle', 'navigation'],
    shortcuts: [
      { name: site.nav.find, url: '/en/search' },
      { name: bangla.nav.find, url: '/bn/search' },
    ],
    display: 'standalone',
    background_color: '#ffffff',
    theme_color: '#1a3358',
    icons: [
      { src: '/icons/findspace-icon.svg', sizes: 'any', type: 'image/svg+xml' },
      { src: '/icons/icon-192.png', sizes: '192x192', type: 'image/png' },
      { src: '/icons/icon-512.png', sizes: '512x512', type: 'image/png' },
      {
        src: '/icons/icon-maskable-512.png',
        sizes: '512x512',
        type: 'image/png',
        purpose: 'maskable',
      },
    ],
  };
}
