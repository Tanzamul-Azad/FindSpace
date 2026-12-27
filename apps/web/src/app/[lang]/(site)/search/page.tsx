import { alternates } from '@/lib/site';
import type { Metadata } from 'next';
import { Suspense } from 'react';
import { PageTransition } from '@/components/page-transition';
import { getDictionary } from '@/i18n/dictionary';
import { canonicalSearch } from '@/lib/public-pages';
import { SearchResults } from '@/features/search/search-results';
import { SearchSkeleton } from '@/features/search/search-skeleton';

export async function generateMetadata({
  searchParams,
}: PageProps<'/[lang]/search'>): Promise<Metadata> {
  const { locale, t } = await getDictionary();
  return {
    title: t.search.metaTitle,
    description: t.search.metaDescription,
    alternates: alternates(locale, canonicalSearch(await searchParams)),
  };
}

export default async function SearchPage({ searchParams }: PageProps<'/[lang]/search'>) {
  const { locale, t } = await getDictionary();
  return (
    <PageTransition>
      <Suspense fallback={<SearchSkeleton t={t} />}>
        <SearchResults searchParams={searchParams} locale={locale} t={t} />
      </Suspense>
    </PageTransition>
  );
}
