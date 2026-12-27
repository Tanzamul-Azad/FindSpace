import { Suspense } from 'react';
import Link from 'next/link';
import { connection } from 'next/server';
import { redirect } from 'next/navigation';
import { placeName } from '@findspace/contracts';
import { fill } from '@findspace/i18n/format';
import { Skeleton } from '@findspace/ui/skeleton';
import { Wordmark } from '@/components/wordmark';
import { findListing } from '@/features/listing/data';
import { BudgetPlanner } from '@/features/listing/budget-planner';
import { receipt } from '@/features/listing/receipt';
import { ReceiptActions } from '@/features/listing/receipt-actions';
import { getDictionary } from '@/i18n/dictionary';

export async function generateMetadata() {
  const { t } = await getDictionary();
  return { title: t.detail.receipt.title, robots: { index: false, follow: false } };
}
export default function CostPage(props: PageProps<'/[lang]/listing/[id]/cost'>) {
  return (
    <main id="main" className="mx-auto w-[min(42rem,100%-32px)] py-6 md:py-10 print:py-0">
      <Suspense fallback={<Skeleton className="h-96 w-full" />}>
        <Content {...props} />
      </Suspense>
    </main>
  );
}
async function Content({ params }: PageProps<'/[lang]/listing/[id]/cost'>) {
  await connection();
  const { id } = await params;
  const { locale, t } = await getDictionary();
  const listing = await findListing(id);
  const back = '/' + locale + '/listing/' + encodeURIComponent(id);
  if (!listing) redirect(back);
  const { cost: c, receipt: r } = t.detail;
  const summary = receipt(listing, locale, t);
  const title = fill(t.listing.categoryIn, {
    category: t.listing.category[listing.category],
    block: placeName(listing.block, locale),
  });
  const stamp = new Date(listing.confirmedAt);
  const date = fill(r.updated, {
    date: new Intl.DateTimeFormat(locale === 'bn' ? 'bn-BD' : 'en-GB', {
      day: 'numeric',
      month: 'short',
      year: 'numeric',
      timeZone: 'Asia/Dhaka',
    }).format(stamp),
  });
  const sections = [
    [c.monthly, summary.monthlyLines, summary.monthly],
    [c.moveIn, summary.upfrontLines, summary.due],
  ] as const;
  const notes = [
    summary.partial ? c.partial : '',
    summary.unknownAdvance ? c.advanceUnknown : '',
    r.note,
  ].filter(Boolean);
  const sample = id.startsWith('s-') ? r.example : '';
  const text = [
    t.common.brand,
    sample,
    r.title,
    title,
    date,
    ...sections.flatMap(([label, lines, value]) => [
      ...lines.map((row) => row.join(' — ')),
      label + ' — ' + value,
    ]),
    ...notes,
  ]
    .filter(Boolean)
    .join('\n');
  return (
    <>
      <Link
        className="mb-3 inline-flex min-h-11 items-center text-navy underline underline-offset-4 print:hidden"
        href={back}
      >
        {r.return}
      </Link>
      <article className="rounded-lg border border-line bg-surface p-5 md:p-9 print:border-0 print:p-0">
        <div className="flex items-center justify-between gap-3 text-xl">
          <Wordmark name={t.common.brand} />
          <span className="text-sm text-muted">{sample}</span>
        </div>
        <h1 className="mt-6 text-3xl tracking-tight md:text-4xl">{r.title}</h1>
        <p className="mt-2 text-lg">{title}</p>
        <p className="text-sm text-muted">{date}</p>
        {sections.map(([label, lines, value]) => (
          <section
            className="mt-6 break-inside-avoid border-t border-line pt-4 tabular-nums"
            key={label}
          >
            <h2 className="flex flex-wrap items-baseline justify-between gap-2 text-lg text-navy">
              {label}
              <span className="text-2xl font-medium">{value}</span>
            </h2>
            <dl className="mt-3 space-y-2">
              {lines.map(([part, amount]) => (
                <div key={part} className="flex flex-wrap justify-between gap-x-4">
                  <dt className="text-muted">{part}</dt>
                  <dd className="ml-auto">{amount}</dd>
                </div>
              ))}
            </dl>
          </section>
        ))}
        <div className="mt-6 space-y-2 border-t border-dashed border-line-strong pt-4 text-sm text-muted">
          {notes.map((note) => (
            <p key={note}>{note}</p>
          ))}
        </div>
        <BudgetPlanner
          key={id}
          charges={{
            rent: listing.rent,
            serviceCharge: listing.serviceCharge,
            utilitiesEstimate: listing.utilitiesEstimate,
            advanceMonths: listing.advanceMonths,
          }}
          locale={locale}
          t={t.detail.planner}
          c={c}
          from={t.listing.from}
        />
      </article>
      <ReceiptActions text={text} t={r} />
    </>
  );
}
