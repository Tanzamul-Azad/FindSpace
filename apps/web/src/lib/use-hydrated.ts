'use client';

import { useSyncExternalStore } from 'react';

const subscribe = () => () => {};
const client = () => true;
const server = () => false;

/** Prevent native GET submissions before client-only forms can handle fields and validation. */
export function useHydrated() {
  return useSyncExternalStore(subscribe, client, server);
}
