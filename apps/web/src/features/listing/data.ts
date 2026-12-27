import 'server-only';
import { cache } from 'react';
import { Alternatives, ListingDetail, SearchResult, type ListingCard } from '@findspace/contracts';
import { serverFind, serverGet } from '@/lib/server-api';

/** Reuse one current public result across the metadata, body and streamed
 * sections of this render. Never carry listing status over to another request. */
export const findListing = cache((id: string): Promise<ListingDetail | null> =>
  serverFind('/v1/listings/' + encodeURIComponent(id), ListingDetail),
);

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
