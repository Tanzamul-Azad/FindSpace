import { Eye, MessageCircle, CalendarDays, UsersRound } from 'lucide-react';
import { fill } from '@findspace/i18n/format';
import type { Entry } from './portfolio';
import type { WorkspaceProps } from './workspace-page';

export function Activity({
  metric: m,
  t,
  compact,
  n,
}: {
  metric: Entry['metric'];
  t: WorkspaceProps['t']['performance'];
  compact: boolean;
  n: (value: number) => string;
}) {
  if (!m)
    return (
      <p role="alert" className="px-5 pb-5 text-accent">
        {t.error}
      </p>
    );
  if (!(m.views || m.inquiries || m.visits || m.attended || m.reveals))
    return <p className="px-5 pb-5 text-muted md:px-6">{t.noActivity}</p>;
  if (compact)
    return (
      <dl className="mt-auto grid grid-cols-2 gap-3 border-t border-line px-5 py-4 tabular-nums md:px-6">
        {[
          [t.views, n(m.views)],
          [t.inquiries, n(m.inquiries)],
          [
            t.answered,
            m.inquiries ? n(Math.round((100 * m.answered) / m.inquiries)) + '%' : t.noRate,
          ],
          [t.visits, n(m.visits)],
        ].map(([label, value]) => (
          <div key={label}>
            <dt className="text-sm text-muted">{label}</dt>
            <dd className="text-lg font-medium">{value}</dd>
          </div>
        ))}
      </dl>
    );
  return (
    <>
      {' '}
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
            <dd className="mt-2 text-3xl font-medium tracking-tight md:text-4xl">{n(value)}</dd>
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
  );
}
