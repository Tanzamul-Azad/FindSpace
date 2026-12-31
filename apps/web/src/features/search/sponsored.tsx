'use client';
import Link from 'next/link';
import { useEffect, useState } from 'react';
import { costOf, placeName, SponsoredMatches, type ListingCard } from '@findspace/contracts';
import { fill } from '@findspace/i18n/format';
import type { Locale } from '@findspace/i18n/locales';
import { api } from '@/lib/api';
import { formatTotal } from '../listing/format-total';
import type { Dictionary } from '@/i18n/dictionary';
import { reserveExposure } from './exposure';

export function Sponsored({
  filters,
  locale,
  label,
  match,
  category,
  categoryIn,
  from,
}: { filters: string; locale: Locale; label: string; match: string } & Pick<
  Dictionary['listing'],
  'category' | 'categoryIn' | 'from'
>) {
  const [shown, setShown] = useState<ListingCard>();
  useEffect(() => {
    const controller = new AbortController();
    let timer: number | undefined;
    void api('/v1/sponsored-matches?' + filters, {
      schema: SponsoredMatches,
      fresh: true,
      signal: controller.signal,
    })
      .then((rows) => {
        if (!rows.length || controller.signal.aborted || document.hidden) return;
        const now = Date.now();
        const offers = rows.filter((row) => Date.parse(row.endsAt) > now);
        const id = reserveExposure(
          offers.map((row) => row.listing.id),
          now,
          window.localStorage,
        );
        const item = offers.find((row) => row.listing.id === id);
        if (item) {
          setShown(item.listing);
          timer = window.setTimeout(
            () => setShown(undefined),
            Math.min(Date.parse(item.endsAt) - now, 60000),
          );
        }
      })
      .catch(() => {
        /* Organic search works with blocked storage or a failed promotion feed. */
      });
    return () => {
      controller.abort();
      window.clearTimeout(timer);
    };
  }, [filters]);
  if (!shown) return null;
  const cost = costOf(shown);
  return (
    <aside className="mt-4 rounded-lg border border-line-strong bg-tint-sky px-4 py-3">
      <Link
        className="flex min-h-11 flex-wrap items-center gap-x-4 gap-y-1 text-sm text-navy"
        href={'/' + locale + '/listing/' + shown.id}
      >
        <span className="font-semibold">{label}</span>
        <span className="text-muted">{match}</span>
        <span className="font-medium underline underline-offset-4">
          {fill(categoryIn, {
            category: category[shown.category],
            block: placeName(shown.block, locale),
          })}
        </span>
        <strong className="ms-auto">
          {formatTotal(cost.monthly, cost.monthlyIsPartial, locale, from)}
        </strong>
      </Link>
    </aside>
  );
}
