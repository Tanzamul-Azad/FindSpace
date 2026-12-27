import 'server-only';
import { cacheLife } from 'next/cache';
import { Alternatives, ListingDetail, SearchResult, type ListingCard } from '@findspace/contracts';
import { serverFind, serverGet } from '@/lib/server-api';

/** One listing as search shows it right now, or null when it is not shown (or never existed). */
export function findListing(id: string): Promise<ListingDetail | null> {
  return serverFind(`/v1/listings/${encodeURIComponent(id)}`, ListingDetail);
}

async function keptListing(id: string): Promise<ListingDetail | null> {
  'use cache';
  cacheLife({ stale: 0, revalidate: 10, expire: 25 });
  return findListing(id);
}

/**
 * The same, for the page shell and metadata: refreshed after ten seconds, with a 25 second expiry, so nobody reads a price or a rule the owner has since changed. Anything
 * that depends on the time (freshness, availability, checks) comes from `findListing` per request.
 * "Not here" is never taken from the cache: the place may have been approved a second ago, and an
 * alert is sending people to it.
 */
export async function findListingShell(id: string): Promise<ListingDetail | null> {
  return (await keptListing(id)) ?? findListing(id);
}

/** Only the public alternatives are returned when an approved home is rented. */
export async function alternatives(id: string) {
  try {
    return await serverGet(
      '/v1/listings/' + encodeURIComponent(id) + '/alternatives',
      Alternatives,
    );
  } catch {
    return { rented: false, results: [] };
  }
}

/** What to offer when a place is gone. A page that already says "not here" never fails over this. */
export async function freshestListings(limit = 3): Promise<ListingCard[]> {
  try {
    return (await serverGet(`/v1/listings?limit=${limit}`, SearchResult)).results;
  } catch {
    return [];
  }
}
