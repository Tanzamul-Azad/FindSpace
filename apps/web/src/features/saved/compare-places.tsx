import { formatTotal } from '../listing/format-total';
import { ListingPhoto } from '../listing/listing-photo';
import Link from 'next/link';
import { ArrowLeft, ArrowUpRight } from 'lucide-react';
import { useState, type ReactNode } from 'react';
import { commutePlaces } from '@findspace/contracts';
import { fill, formatDay, formatNumber, formatShortDate, formatTaka } from '@findspace/i18n/format';
import { buttonStyles } from '@findspace/ui/button';
import { cn } from '@findspace/ui/cn';
import { differences, cashForStay, stayLengths, type StayLength } from './compare-facts';
import type { SavedPlace } from './saved-content';
import type { SavedProps } from './saved-workspace';

interface CompareProps extends SavedProps {
  places: SavedPlace[];
  back: string;
  listingHref: (id: string) => string;
  now: Date;
}

/** "Mirpur 10" stays on one line: a number never stands alone under its area. */
const keepNumber = (title: string) => title.replace(/ (?=\p{Nd}+$)/u, '\u00a0');

export function ComparePlaces({ locale, text, places, back, listingHref, now }: CompareProps) {
  const { saved: s, cost, listing: l, commute, availability } = text;
  const amount = (value: number | null) =>
    value === null ? cost.unknown : formatTaka(value, locale);
  const destinations = commutePlaces.filter((to) =>
    places.some(({ listing }) => listing.commutes.some((trip) => trip.to === to)),
  );
  const rows: { label: string; value: (p: SavedPlace) => ReactNode; highlight?: boolean }[] = [
    { label: cost.monthly, value: (p) => p.monthly, highlight: true },
    { label: cost.moveIn, value: (p) => p.moveIn, highlight: true },
    { label: s.confirmation, value: (p) => p.confirmed },
    {
      label: s.timing,
      value: ({ listing }) =>
        Date.parse(`${listing.availableFrom}T00:00:00+06:00`) <= now.getTime()
          ? availability.now
          : fill(availability.from, { date: formatDay(listing.availableFrom, locale) }),
    },
    ...destinations.map((to) => ({
      label: l.places[to],
      value: ({ listing }: SavedPlace) => {
        const trip = listing.commutes.find((item) => item.to === to);
        return trip
          ? fill(s.route, { min: formatNumber(trip.minutes, locale), mode: commute[trip.mode] })
          : s.noRoute;
      },
    })),
    { label: cost.rent, value: (p) => amount(p.listing.rent) },
    { label: cost.service, value: (p) => amount(p.listing.serviceCharge) },
    { label: cost.utilities, value: (p) => amount(p.listing.utilitiesEstimate) },
    {
      label: text.advance,
      value: ({ listing }) =>
        listing.advanceMonths === null ? cost.unknown : formatNumber(listing.advanceMonths, locale),
    },
    {
      label: text.audience,
      value: ({ listing }) => (listing.gender === 'any' ? text.any : l.gender[listing.gender]),
    },
    {
      label: text.facts.title,
      value: ({ listing }) => (
        <>
          <span className="block">
            {fill(text.facts.floor, {
              floor: formatNumber(listing.floor, locale),
              floors: formatNumber(listing.floors, locale),
            })}
          </span>
          {listing.bathroom === 'attached' ? text.facts.bathAttached : text.facts.bathShared}
          {listing.roomShare && (
            <span className="block">
              {fill(text.facts.share, { n: formatNumber(listing.roomShare, locale) })}
            </span>
          )}
        </>
      ),
    },
    {
      label: text.included,
      value: (p) =>
        p.listing.features.map((feature) => l.features[feature]).join(', ') || cost.unknown,
    },
    {
      label: text.checks,
      value: ({ listing }) =>
        listing.checks.length
          ? listing.checks.map((check) => (
              <span className="block py-0.5 text-[15px]" key={check.kind}>
                {fill(l.checks[check.kind], { date: formatShortDate(new Date(check.at), locale) })}
              </span>
            ))
          : cost.unknown,
    },
  ];
  // Two seats in one block share a name, so they are told apart by their order.
  const [one, two] = places;
  const names =
    one && two && one.title === two.title ? [s.first, s.second] : places.map(({ title }) => title);
  const apart =
    one && two
      ? differences(one, two).map((found) => {
          const place = names[found.better] ?? '';
          if (found.kind === 'closer')
            return fill(s.closer, {
              place,
              min: formatNumber(found.minutes, locale),
              to: l.places[found.to],
            });
          return fill(found.kind === 'monthly' ? s.monthlyLess : s.moveInLess, {
            place,
            amount: formatTaka(found.amount, locale),
          });
        })
      : [];
  return (
    <div className="mx-auto max-w-5xl py-6 md:py-10">
      <Link
        href={back}
        className="inline-flex min-h-11 items-center gap-2 text-[15px] text-navy hover:underline"
        transitionTypes={['nav-back']}
      >
        <ArrowLeft aria-hidden="true" className="size-4" />
        {s.change}
      </Link>
      <h1
        id="comparison-title"
        className="title-reveal mt-1 text-[2rem] leading-tight tracking-[-0.03em] md:text-[2.75rem]"
      >
        {s.compareTitle}
      </h1>
      {places.length !== 2 ? (
        <div className="mt-6 flex min-h-72 flex-col items-start justify-between gap-10 rounded-xl bg-navy p-6 text-on-midnight md:min-h-96 md:p-12">
          <p className="max-w-[20ch] text-[1.75rem] leading-[1.12] font-medium tracking-[-0.035em] text-balance md:text-[2.75rem] [&:lang(bn)]:leading-[1.35]">
            {s.missing}
          </p>
          <Link
            href={`/${locale}/me/saved`}
            className={buttonStyles({ variant: 'on-dark' })}
            transitionTypes={['nav-back']}
          >
            {s.title}
          </Link>
        </div>
      ) : (
        <>
          <div className="mt-6 grid grid-cols-2 gap-2 md:gap-4">
            {places.map(({ listing }) => (
              <div
                key={listing.id}
                className="relative aspect-square overflow-hidden rounded-lg bg-subtle md:aspect-[16/10]"
              >
                <ListingPhoto
                  unavailable={l.photoUnavailable}
                  src={listing.photoUrl}
                  alt=""
                  sizes="(min-width: 1072px) 504px, 48vw"
                />
              </div>
            ))}
          </div>
          {apart.length > 0 && (
            <section
              aria-labelledby="set-apart"
              className="mt-2 rounded-lg bg-midnight px-5 py-5 text-on-midnight md:mt-4 md:px-8 md:py-6"
            >
              <h2 id="set-apart" className="text-[15px] text-on-midnight-muted">
                {s.glance}
              </h2>
              <ul className="mt-2 space-y-1.5 text-lg leading-snug md:text-xl">
                {apart.map((line) => (
                  <li key={line}>{line}</li>
                ))}
              </ul>
            </section>
          )}
          {places.some((place) => place.cost.monthlyIsPartial) && (
            <p className="mt-2 rounded-lg bg-tint-mist px-5 py-4 text-[15px] md:mt-4 md:px-8">
              {s.partial}
            </p>
          )}
          <StayBudget places={places} names={names} locale={locale} text={text} />
          <table
            aria-labelledby="comparison-title"
            className="mt-2 w-full table-fixed border-separate border-spacing-0 text-center text-[15px]"
          >
            <thead className="sticky top-14 z-10 bg-canvas md:top-16">
              <tr>
                {places.map(({ listing, title }) => (
                  <th key={listing.id} scope="col" className="px-1 py-2 font-medium">
                    <Link
                      className="inline-flex min-h-11 items-center gap-1 text-navy hover:underline md:text-xl"
                      href={listingHref(listing.id)}
                    >
                      {keepNumber(title)}
                      <ArrowUpRight className="size-4 shrink-0" aria-hidden="true" />
                    </Link>
                  </th>
                ))}
              </tr>
            </thead>
            {rows.map(({ label, value, highlight }, index) => (
              <tbody key={label} className={highlight ? 'bg-tint-sky' : 'bg-surface'}>
                <tr>
                  <th
                    id={`row-${index}`}
                    scope="rowgroup"
                    colSpan={2}
                    className="border-t border-line pt-4 text-[15px] font-normal text-muted"
                  >
                    {label}
                  </th>
                </tr>
                <tr>
                  {places.map((place) => (
                    <td
                      key={place.listing.id}
                      className={cn(
                        'px-2 pt-1 pb-4 align-top tabular-nums first:border-r first:border-line md:px-5',
                        highlight ? 'text-xl tracking-tight md:text-[2rem]' : 'md:text-lg',
                        label === s.confirmation && 'text-fresh-ink',
                      )}
                    >
                      {value(place)}
                    </td>
                  ))}
                </tr>
              </tbody>
            ))}
          </table>
          <p className="mt-4 text-[15px] text-muted">{commute.note}</p>
        </>
      )}
    </div>
  );
}

function StayBudget({
  places,
  names,
  locale,
  text,
}: Pick<CompareProps, 'places' | 'locale' | 'text'> & { names: string[] }) {
  const [months, setMonths] = useState<StayLength>(6);
  const t = text.saved;
  const label = (value: number) => fill(t.months, { n: formatNumber(value, locale) });
  return (
    <section aria-labelledby="stay-budget" className="mt-4 rounded-lg bg-tint-sky p-4 md:p-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h2 id="stay-budget" className="text-lg font-medium">
          {t.cashTitle}
        </h2>
        <div
          role="group"
          aria-label={t.duration}
          className="inline-flex gap-1 rounded-full bg-surface p-1"
        >
          {stayLengths.map((n) => (
            <button
              key={n}
              type="button"
              aria-pressed={months === n}
              className={cn(
                'min-h-11 min-w-11 rounded-full px-3 text-sm font-medium',
                months === n ? 'bg-navy text-on-midnight' : 'text-navy hover:bg-tint-mist',
              )}
              onClick={() => setMonths(n)}
            >
              {label(n)}
            </button>
          ))}
        </div>
      </div>
      <dl
        aria-live="polite"
        aria-atomic="true"
        className="mt-4 grid grid-cols-2 divide-x divide-line-strong text-center"
      >
        {places.map(({ listing, cost }, i) => {
          const sum = cashForStay(cost, listing.minStayMonths, months);
          const value =
            sum.kind === 'minimum'
              ? fill(t.stayMinimum, { n: formatNumber(sum.minimum, locale) })
              : sum.kind === 'unknown'
                ? text.cost.unknown
                : formatTotal(sum.amount, sum.kind === 'from', locale, text.listing.from);
          return (
            <div key={listing.id} className="px-2">
              <dt className="text-sm text-muted">{names[i]}</dt>
              <dd className="mt-1 text-lg font-medium text-navy tabular-nums md:text-2xl">
                <span className="sr-only">{label(months)} </span>
                {value}
              </dd>
            </div>
          );
        })}
      </dl>
      <p className="mt-4 text-sm leading-relaxed text-muted">{t.cashBasis}</p>
    </section>
  );
}
