'use client';
import { useEffect } from 'react';
import { api, newIdempotencyKey } from '@/lib/api';

/** Do not count link prefetch, a background tab or a momentary navigation. */
export function Impression({ id }: { id: string }) {
  useEffect(() => {
    let timer: number | undefined;
    let sent = false;
    const key = newIdempotencyKey();
    const schedule = () => {
      window.clearTimeout(timer);
      if (sent || document.visibilityState !== 'visible' || !navigator.onLine) return;
      timer = window.setTimeout(() => {
        sent = true;
        void api('/v1/listing-impressions', {
          method: 'POST',
          body: { listing: id },
          idempotencyKey: key,
          schema: { safeParse: () => ({ success: true, data: true }) },
        }).catch(() => {
          sent = false;
        });
      }, 1000);
    };
    schedule();
    document.addEventListener('visibilitychange', schedule);
    window.addEventListener('online', schedule);
    return () => {
      window.clearTimeout(timer);
      document.removeEventListener('visibilitychange', schedule);
      window.removeEventListener('online', schedule);
    };
  }, [id]);
  return null;
}
