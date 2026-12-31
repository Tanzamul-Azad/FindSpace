'use client';

import { useSyncExternalStore } from 'react';

// A 30-day pause exceeds a browser timer's signed 32-bit range. Recheck
// daily, on return from sleep, and at the exact end without polling the API.
export function useAlertPause(until: string | null | undefined) {
  const end = until ? Date.parse(until) : 0;
  return useSyncExternalStore(
    (notify) => {
      if (!end || end <= Date.now()) return () => {};
      let timer: number;
      const schedule = () => {
        window.clearTimeout(timer);
        const left = end - Date.now();
        if (left <= 0) notify();
        else timer = window.setTimeout(schedule, Math.min(left, 86_400_000));
      };
      schedule();
      document.addEventListener('visibilitychange', schedule);
      return () => {
        window.clearTimeout(timer);
        document.removeEventListener('visibilitychange', schedule);
      };
    },
    () => end > Date.now(),
    () => false,
  );
}
