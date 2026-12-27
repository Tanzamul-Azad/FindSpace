'use client';
import { useEffect, useState } from 'react';
import { Download, Check } from 'lucide-react';
import type { Locale } from '@findspace/i18n/locales';
import type { Dictionary } from '@/i18n/dictionary';
import { currentCopies, shelfKey, type Snapshot } from '@/lib/offline';

export function OfflineCopy({
  id,
  title,
  price,
  locale,
  t,
}: Omit<Snapshot, 'at'> & { locale: Locale; t: Dictionary['detail']['offline'] }) {
  const [ready, setReady] = useState(false);
  const [saved, setSaved] = useState(false);
  const [failed, setFailed] = useState(false);
  useEffect(() => {
    if (!('serviceWorker' in navigator)) return;
    let active = true;
    const sync = () => {
      if (!active) return;
      try {
        setSaved(
          currentCopies(localStorage.getItem(shelfKey), Date.now()).some((c) => c.id === id),
        );
        setReady(true);
      } catch {
        setFailed(true);
      }
    };
    void navigator.serviceWorker.ready.then(sync, () => {});
    window.addEventListener('storage', sync);
    window.addEventListener('pageshow', sync);
    return () => {
      active = false;
      window.removeEventListener('storage', sync);
      window.removeEventListener('pageshow', sync);
    };
  }, [id]);
  const toggle = () => {
    try {
      const at = Date.now();
      const keep = currentCopies(localStorage.getItem(shelfKey), at).filter((row) => row.id !== id);
      if (!saved) keep.unshift({ id, title, price, at });
      localStorage.setItem(shelfKey, JSON.stringify(keep.slice(0, 12)));
      setSaved(!saved);
      setFailed(false);
    } catch {
      setFailed(true);
    }
  };
  return (
    <div className="mt-2 border-t border-line pt-2">
      <div className="flex flex-wrap items-center justify-between gap-x-3 text-sm font-medium text-navy">
        <button
          type="button"
          disabled={!ready}
          aria-pressed={saved}
          onClick={toggle}
          className="inline-flex min-h-11 items-center gap-2 hover:underline disabled:opacity-60"
        >
          {saved ? (
            <Check size={17} aria-hidden="true" />
          ) : (
            <Download size={17} aria-hidden="true" />
          )}
          {saved ? t.remove : t.save}
        </button>
        {ready && (
          <a
            className="inline-flex min-h-11 items-center underline underline-offset-4"
            href={'/offline.html?lang=' + locale}
          >
            {t.all}
          </a>
        )}
      </div>
      <p role="status" className="text-[13px] text-muted">
        {failed ? t.failed : ready ? t.note : t.unsupported}
      </p>
    </div>
  );
}
