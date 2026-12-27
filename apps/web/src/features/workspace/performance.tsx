'use client';
import { Eye, MessageCircle, CalendarDays, UsersRound } from 'lucide-react';
import { useEffect, useState } from 'react';
import { OwnerPerformance } from '@findspace/contracts';
import { fill, formatNumber } from '@findspace/i18n/format';
import { Button } from '@findspace/ui/button';
import { Skeleton } from '@findspace/ui/skeleton';
import { api } from '@/lib/api';
import type { Unit } from './unit';
import type { WorkspaceProps } from './workspace-page';

export function Performance({
  rows,
  locale,
  t,
}: {
  rows: Unit[];
  locale: WorkspaceProps['locale'];
  t: WorkspaceProps['t']['performance'];
}) {
  const [data, setData] = useState<OwnerPerformance | null>();
  const [attempt, setAttempt] = useState(0);
  useEffect(() => {
    const controller = new AbortController();
    void api('/v1/me/performance', {
      schema: OwnerPerformance,
      fresh: true,
      signal: controller.signal,
    }).then(
      (metrics) => {
        if (!controller.signal.aborted) setData(metrics);
      },
      () => {
        if (!controller.signal.aborted) setData(null);
      },
    );
    return () => controller.abort();
  }, [attempt]);
  if (data === null)
    return (
      <div>
        <p role="alert" className="mb-4">
          {t.error}
        </p>
        <Button
          onClick={() => {
            setData(undefined);
            setAttempt((a) => a + 1);
          }}
        >
          {t.retry}
        </Button>
      </div>
    );
  if (!data) return <Skeleton className="h-56 w-full" />;
  const byId = new Map(data.map((item) => [item.listing, item]));
  const n = (amount: number) => formatNumber(amount, locale);
  return (
    <section className="space-y-5">
      {!rows.length && <p className="rounded-lg bg-surface p-6">{t.noPlaces}</p>}
      {rows.map((row) => {
        const m = byId.get(row.id);
        const hasData = m && (m.views || m.inquiries || m.visits || m.attended || m.reveals);
        return (
          <article
            key={row.id}
            className="overflow-hidden rounded-lg border border-line bg-surface"
          >
            <header className="flex flex-wrap items-center justify-between gap-2 px-5 py-4 md:px-6">
              <h2 className="text-xl font-medium tracking-tight">{row.name}</h2>
              {row.monthly > 0 && <span className="text-muted tabular-nums">{row.amount}</span>}
            </header>
            {!m ? (
              <p role="alert" className="px-5 pb-5 text-accent">
                {t.error}
              </p>
            ) : !hasData ? (
              <p className="px-5 pb-5 text-muted md:px-6">{t.noActivity}</p>
            ) : (
              <>
                <dl className="grid grid-cols-2 gap-x-4 gap-y-6 bg-midnight px-5 py-6 text-on-midnight tabular-nums md:grid-cols-4 md:px-6">
                  {(
                    [
                      [Eye, t.views, m.views],
                      [MessageCircle, t.inquiries, m.inquiries],
                      [CalendarDays, t.visits, m.visits],
                      [UsersRound, t.attended, m.attended],
                    ] as const
                  ).map(([Icon, label, value]) => (
                    <div key={label} className="flex min-w-0 flex-col justify-between">
                      <dt className="flex items-start gap-2 text-sm text-on-midnight-muted">
                        <Icon className="mt-0.5 size-4 shrink-0" aria-hidden="true" />
                        {label}
                      </dt>
                      <dd className="mt-2 text-3xl font-medium tracking-tight md:text-4xl">
                        {n(value)}
                      </dd>
                    </div>
                  ))}
                </dl>
                <dl className="grid gap-4 p-5 tabular-nums md:grid-cols-3 md:px-6">
                  {[
                    [
                      t.answered,
                      m.inquiries === 0
                        ? t.noRate
                        : fill(t.rate, {
                            percent: n(Math.round((100 * m.answered) / m.inquiries)),
                            answered: n(m.answered),
                            total: n(m.inquiries),
                          }),
                    ],
                    [t.minutes, m.minutes === null ? t.none : fill(t.minute, { n: n(m.minutes) })],
                    [t.reveals, n(m.reveals)],
                  ].map(([label, value]) => (
                    <div
                      key={label}
                      className="flex flex-wrap items-baseline justify-between gap-x-2 md:block"
                    >
                      <dt className="text-sm text-muted">{label}</dt>
                      <dd className="text-lg font-medium md:mt-1 md:text-xl">{value}</dd>
                    </div>
                  ))}
                </dl>
              </>
            )}
          </article>
        );
      })}
      <details className="text-sm text-muted">
        <summary className="min-h-11 cursor-pointer py-3 font-medium text-navy">{t.about}</summary>
        <p className="max-w-prose leading-relaxed">{t.note}</p>
      </details>
    </section>
  );
}
