'use client';
import { pruneCopies } from '@/lib/offline';
import { useEffect } from 'react';

export function OfflineRegistration() {
  useEffect(() => {
    pruneCopies();
    if (process.env.NODE_ENV !== 'production' || !('serviceWorker' in navigator)) return;
    const start = () => {
      void navigator.serviceWorker.register('/sw.js', { updateViaCache: 'none' }).catch(() => {
        /* Optional in private browsing. */
      });
    };
    if (document.readyState === 'complete') start();
    else window.addEventListener('load', start, { once: true });
    return () => window.removeEventListener('load', start);
  }, []);
  return null;
}
