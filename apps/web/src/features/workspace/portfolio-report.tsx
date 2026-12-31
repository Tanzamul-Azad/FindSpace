'use client';
import { useState } from 'react';
import { ChartNoAxesColumn, ArrowRight, Download } from 'lucide-react';
import { fill, formatNumber, formatShortDate } from '@findspace/i18n/format';
import { cn } from '@findspace/ui/cn';
import type { OwnerProps } from './workspace-page';
import {
  orders,
  scopes,
  selectPlaces,
  totals,
  type Entry,
  type Scope,
  type Order,
} from './portfolio';
import { portfolioCsv, downloadPortfolio } from './portfolio-export';
import { Activity } from './activity';
import { secondary } from './shared';

export type ReportProps = Pick<OwnerProps, 'locale' | 'labels'> & {
  workspace: OwnerProps['t'];
  manage: (id: string) => void;
};
const select =
  'mt-1 block min-h-11 w-full rounded-sm border border-line-strong bg-surface px-3 text-sm font-medium text-navy hover:border-navy';

export function PortfolioReport({
  entries,
  workspace,
  labels,
  locale,
  manage,
}: ReportProps & { entries: Entry[] }) {
  const [failed, setFailed] = useState(false);
  const [scope, setScope] = useState<Scope>('all');
  const [order, setOrder] = useState<Order>('priority');
  const [compact, setCompact] = useState(entries.length > 1);
  const t = workspace.performance;
  const shown = selectPlaces(entries, scope, order);
  const summary = totals(shown);
  const n = (value: number) => formatNumber(value, locale);
  const measure = (value: number) => (summary.covered ? n(value) : labels.missing);
  const missing = entries.some((e) => !e.metric);
  function download() {
    try {
      downloadPortfolio(portfolioCsv(shown, { t: workspace, locale, labels }));
      setFailed(false);
    } catch {
      setFailed(true);
    }
  }
  return (
    <section aria-labelledby="portfolio-title" className="space-y-5">
      <div className="rounded-lg bg-tint-sky p-5 text-ink md:p-6">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <h2
            id="portfolio-title"
            className="flex items-center gap-2 text-xl font-medium tracking-tight"
          >
            <ChartNoAxesColumn aria-hidden="true" className="size-5 shrink-0" />
            {labels.heading}
          </h2>
          <div className="flex flex-wrap items-center gap-x-4 gap-y-2">
            <p role="status" className="text-sm text-navy">
              {fill(labels.coverage, { n: n(shown.length), total: n(entries.length) })}
            </p>
            <button
              type="button"
              disabled={!shown.length || !summary.covered}
              onClick={download}
              className={cn(secondary, 'gap-2 disabled:opacity-50')}
            >
              <Download size={16} aria-hidden="true" />
              {labels.export}
            </button>
          </div>
        </div>
        {failed && (
          <p role="alert" className="mt-2 text-sm text-accent">
            {labels.downloadFailed}
          </p>
        )}
        {entries.length > 1 && (
          <>
            <div className="mt-4 grid items-end gap-3 sm:grid-cols-2 lg:grid-cols-[minmax(0,1fr)_minmax(0,1fr)_auto]">
              <label className="min-w-0 text-sm">
                {labels.scope}
                <select
                  className={select}
                  value={scope}
                  onChange={(e) => setScope(e.currentTarget.value as Scope)}
                >
                  {scopes.map((key) => (
                    <option key={key} value={key}>
                      {key === 'live' || key === 'all' ? workspace[key] : labels[key]}
                    </option>
                  ))}
                </select>
              </label>
              <label className="min-w-0 text-sm">
                {labels.order}
                <select
                  className={select}
                  value={order}
                  onChange={(e) => setOrder(e.currentTarget.value as Order)}
                >
                  {orders.map((key) => (
                    <option key={key} value={key}>
                      {key === 'priority' ? labels.priority : t[key]}
                    </option>
                  ))}
                </select>
              </label>
              <button type="button" className={secondary} onClick={() => setCompact(!compact)}>
                {compact ? labels.selected : labels.compact}
              </button>
            </div>
            {scope === 'attention' && (
              <p className="mt-3 text-sm leading-relaxed text-navy">{labels.dueHint}</p>
            )}
            {shown.length > 0 && (
              <dl className="mt-5 grid grid-cols-2 gap-4 border-t border-navy/20 pt-4 tabular-nums md:grid-cols-4">
                {[
                  [t.views, measure(summary.views)],
                  [t.inquiries, measure(summary.inquiries)],
                  [
                    t.answered,
                    !summary.covered
                      ? labels.missing
                      : summary.reply === null
                        ? labels.noReply
                        : n(summary.reply) + '%',
                  ],
                  [t.visits, measure(summary.visits)],
                ].map(([label, value]) => (
                  <div key={label} className="flex flex-col justify-between gap-1">
                    <dt className="text-sm text-navy">{label}</dt>
                    <dd
                      className={cn(
                        'tracking-tight',
                        value === labels.missing || value === labels.noReply
                          ? 'text-base'
                          : 'text-3xl md:text-4xl',
                      )}
                    >
                      {value}
                    </dd>
                  </div>
                ))}
              </dl>
            )}
          </>
        )}
        {missing && (
          <p role="alert" className="mt-3 text-sm text-accent">
            {labels.partial}
          </p>
        )}
        {shown.length === 0 && (
          <div className="mt-4 flex flex-wrap items-center gap-3">
            <p>{labels.empty}</p>
            <button type="button" className={secondary} onClick={() => setScope('all')}>
              {labels.reset}
            </button>
          </div>
        )}
      </div>
      <div className={cn(compact && 'grid gap-4 xl:grid-cols-2', !compact && 'space-y-5')}>
        {shown.map(({ row, state, due, metric, unanswered, attention }) => {
          const next = due
            ? fill(labels[due.kind], { date: formatShortDate(new Date(due.at), locale) })
            : null;
          return (
            <article
              key={row.id}
              className="flex min-w-0 flex-col overflow-hidden rounded-lg border border-line-strong bg-surface text-ink"
            >
              <header className="flex flex-wrap items-start justify-between gap-3 px-5 py-4 md:px-6">
                <div className="min-w-0">
                  <h3 className="text-xl font-medium tracking-tight">{row.name}</h3>
                  <p className="mt-1 text-sm text-muted tabular-nums">{row.amount}</p>
                  <p
                    className={cn(
                      'mt-2 text-sm leading-relaxed',
                      attention ? 'font-medium text-accent' : 'text-navy',
                    )}
                  >
                    {workspace[state]}
                    {next && <span className="block">{next}</span>}
                  </p>
                  {unanswered > 0 && (
                    <p className="mt-1 text-sm text-accent">
                      {fill(labels.waiting, { n: n(unanswered) })}
                    </p>
                  )}
                </div>
                <button
                  type="button"
                  className="inline-flex min-h-11 items-center gap-1.5 text-sm font-medium text-navy underline-offset-4 hover:underline"
                  onClick={() => manage(row.id)}
                >
                  {labels.manage}
                  <span className="sr-only"> {row.name}</span>
                  <ArrowRight size={16} aria-hidden="true" />
                </button>
              </header>
              <Activity metric={metric} compact={compact} t={t} n={n} />
            </article>
          );
        })}
      </div>
      <details className="text-sm text-muted">
        <summary className="min-h-11 cursor-pointer py-3 font-medium text-navy">{t.about}</summary>
        <p className="max-w-prose leading-relaxed">{t.note}</p>
      </details>
    </section>
  );
}
