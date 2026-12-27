'use client';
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
  const byId = new Map(data.map((row) => [row.listing, row]));
  const n = (amount: number) => formatNumber(amount, locale);
  return (
    <section className="space-y-6">
      <p className="max-w-prose text-sm text-muted">{t.note}</p>
      {rows.map((row) => {
        const m = byId.get(row.id);
        return (
          <article key={row.id} className="border-t border-line py-5">
            <h2 className="text-xl font-medium">{row.name}</h2>
            {m && (m.views || m.inquiries || m.visits || m.reveals || m.attended) ? (
              <dl className="mt-5 grid grid-cols-2 gap-5 tabular-nums md:grid-cols-4">
                {[
                  [t.views, n(m.views)],
                  [t.inquiries, n(m.inquiries)],
                  [t.reveals, n(m.reveals)],
                  [t.visits, n(m.visits)],
                  [t.attended, n(m.attended)],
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
                ].map(([k, v]) => (
                  <div key={k}>
                    <dt className="text-sm text-muted">{k}</dt>
                    <dd className="mt-1 text-xl text-navy md:text-2xl">{v}</dd>
                  </div>
                ))}
              </dl>
            ) : (
              <p className="mt-2 text-muted">{t.noActivity}</p>
            )}
          </article>
        );
      })}
    </section>
  );
}
