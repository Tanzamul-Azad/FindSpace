import type { Locale } from '@findspace/i18n/locales';
import { preferLiteMode } from '@/lib/lite-mode';
import { loadText } from './text';

// Module imports share the browser's module cache. Never warm private data.
export function loadPanel(locale: Locale) {
  return Promise.all([import('./panel'), loadText[locale]()]);
}

export function preparePanel(locale: Locale) {
  if (navigator.onLine === false || preferLiteMode(navigator)) return;
  // An optional preload failure must not interrupt typing or prevent a later open.
  void loadPanel(locale).catch(() => undefined);
}
