import Link from 'next/link';
import { buttonStyles } from '@findspace/ui/button';
import { connection } from 'next/server';
import { alternates, siteUrl } from '@/lib/site';
import type { Metadata } from 'next';
import { notFound } from 'next/navigation';
import { Suspense } from 'react';
import { blocks, costOf, parseSearchQuery, placeName } from '@findspace/contracts';
import { fill, formatTaka } from '@findspace/i18n/format';
import { PageMain } from '@/components/page-main';
import { alternatives, findListing, findListingShell } from '@/features/listing/data';
import { ListingDetailView } from '@/features/listing/listing-detail';
import { ResultsLink } from '@/features/listing/results-link';
import { searchHref } from '@/features/search/href';
import type { Locale } from '@findspace/i18n/locales';
import { SavedIntents } from '@/features/saved/intents';
import type { Dictionary } from '@/i18n/dictionary';
import { ListingSkeleton } from '@/features/listing/listing-skeleton';
import {
  ListingChecks,
  ListingChecksSkeleton,
  ListingStatus,
  ListingStatusSkeleton,
  NearbyListings,
  Row,
} from '@/features/listing/listing-live';
import { getDictionary } from '@/i18n/dictionary';

export async function generateMetadata({
  params,
}: PageProps<'/[lang]/listing/[id]'>): Promise<Metadata> {
  const { id } = await params;
  const { locale, t } = await getDictionary();
  const listing = await findListingShell(id);
  if (!listing) return { title: t.detail.notFound.title, robots: { index: false } };
  const cost = costOf(listing);
  const amount = formatTaka(cost.monthly, locale);
  const values = {
    category: t.listing.category[listing.category],
    block: placeName(listing.block, locale),
    amount: cost.monthlyIsPartial ? fill(t.listing.from, { amount }) : amount,
  };
  const title = fill(t.detail.metaTitle, values);
  const description = fill(t.detail.metaDescription, values);
  const url = siteUrl() + '/' + locale + '/listing/' + encodeURIComponent(id);
  const image =
    siteUrl() +
    '/share/' +
    locale +
    '/' +
    encodeURIComponent(id) +
    '?v=' +
    Date.parse(listing.confirmedAt);
  return {
    title,
    description,
    alternates: alternates(locale, `/listing/${encodeURIComponent(id)}`),
    ...(id.startsWith('s-') && { robots: { index: false } }),
    openGraph: {
      title,
      description,
      url,
      type: 'website',
      siteName: t.common.brand,
      locale: locale === 'bn' ? 'bn_BD' : 'en_GB',
      images: [{ url: image, width: 1200, height: 630, type: 'image/png', alt: description }],
    },
    twitter: { card: 'summary_large_image', title, description, images: [image] },
  };
}

type ListingPageProps = PageProps<'/[lang]/listing/[id]'>;

export default function ListingPage(props: ListingPageProps) {
  return (
    <PageMain>
      <Suspense fallback={<ListingSkeleton />}>
        <ListingContent {...props} />
      </Suspense>
    </PageMain>
  );
}

/** Reads the URL's id, so it sits inside Suspense; with a prefetching link it still renders before the click. */
async function ListingContent({ params, searchParams }: ListingPageProps) {
  const { id } = await params;
  const { locale, t } = await getDictionary();
  await connection();
  const scanned = (await searchParams).via === 'board';
  // Reuse the same live fetch as the streamed status. A recently rented
  // listing should reach its alternatives even during the metadata cache window.
  const listing = await findListing(id);
  if (!listing) {
    const options = await alternatives(id);
    if (!options.rented) notFound();
    return (
      <div className="py-10 md:py-16">
        <h1 className="text-3xl tracking-tight md:text-5xl">{t.detail.rented.title}</h1>
        <p className="mt-4 max-w-prose text-lg text-muted">
          {options.results.length ? t.detail.rented.lead : t.detail.rented.empty}
        </p>
        <Link
          href={'/' + locale + '/search'}
          className={buttonStyles({ variant: 'secondary' }) + ' mt-5'}
        >
          {t.detail.notFound.back}
        </Link>
        <Row
          title={t.detail.more}
          places={options.results}
          now={new Date()}
          locale={locale}
          t={t}
        />
      </div>
    );
  }
  const live = { id, locale, t };
  const areaLink = (
    <ResultsLink
      key="area"
      href={`/${locale}/search?area=${blocks[listing.block].area}`}
      label={t.detail.searchArea}
    />
  );

  return (
    <>
      {scanned && (
        <aside className="mt-4 rounded-md border border-line bg-tint-sky px-5 py-4">
          <p className="font-medium">{t.detail.scanTitle}</p>
          <p className="mt-1 text-sm text-muted">{t.detail.scanNote}</p>
        </aside>
      )}
      <ListingDetailView
        resultsLink={
          <Suspense fallback={areaLink}>
            <SourceResults
              id={id}
              searchParams={searchParams}
              locale={locale}
              label={t.detail.back}
              savedLabel={t.saved.title}
              compareLabel={t.saved.compareTitle}
              saveText={t.search.save}
              fallback={areaLink}
            />
          </Suspense>
        }
        listing={listing}
        locale={locale}
        t={t}
        status={
          <Suspense fallback={<ListingStatusSkeleton />}>
            <ListingStatus {...live} />
          </Suspense>
        }
        checks={
          <Suspense fallback={<ListingChecksSkeleton />}>
            <ListingChecks {...live} />
          </Suspense>
        }
        nearby={
          <Suspense>
            <NearbyListings {...live} />
          </Suspense>
        }
      />
    </>
  );
}

async function SourceResults({
  id,
  searchParams,
  locale,
  label,
  savedLabel,
  compareLabel,
  saveText,
  fallback,
}: {
  id: string;
  searchParams: ListingPageProps['searchParams'];
  locale: Locale;
  label: string;
  savedLabel: string;
  compareLabel: string;
  saveText: Dictionary['search']['save'];
  fallback: React.ReactNode;
}) {
  const raw = await searchParams;
  let link = fallback;
  if (raw.from === 'saved' || raw.from === 'compare') {
    const query = new URLSearchParams();
    if (raw.sort === 'price' || raw.sort === 'fresh') query.set('sort', raw.sort);
    if (typeof raw.shown === 'string' && /^\d+$/.test(raw.shown)) query.set('shown', raw.shown);
    if (typeof raw.pick === 'string' && /^[a-zA-Z0-9_-]+(,[a-zA-Z0-9_-]+)?$/.test(raw.pick))
      query.set('pick', raw.pick);
    const compare = raw.from === 'compare';
    const suffix = query.toString();
    const href = `/${locale}/me/saved${compare ? '/compare' : ''}${suffix ? '?' + suffix : ''}`;
    link = <ResultsLink key={raw.from} href={href} label={compare ? compareLabel : savedLabel} />;
  } else if (raw.from === 'results') {
    const query = parseSearchQuery(raw);
    link = (
      <ResultsLink
        key="results"
        href={searchHref(locale, query, { shown: query.shown })}
        label={label}
      />
    );
  }
  return (
    <>
      {link}
      {raw.save === id && <SavedIntents t={saveText} />}
    </>
  );
}
