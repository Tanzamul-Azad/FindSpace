import { fill } from '@findspace/i18n/format';
import type { Entry } from './portfolio';
import type { OwnerProps } from './workspace-page';

type CsvLabels = Pick<OwnerProps, 'locale' | 'labels'> & {
  t: Pick<OwnerProps['t'], Entry['state'] | 'performance' | 'place'>;
};

function csvCell(value: string | number | null | undefined) {
  if (value == null) return '';
  if (typeof value === 'number') return String(value);
  // A quoted leading formula is still evaluated by spreadsheets.
  const safe = /^[\s\u200B-\u200F]*[=+@-]/u.test(value) ? "'" + value : value;
  return '"' + safe.replaceAll('"', '""') + '"';
}

/** Only aggregate activity and the same public labels as the report. No account or renter fields. */
export function portfolioCsv(entries: Entry[], { labels, locale, t }: CsvLabels) {
  const a = t.performance;
  const dates = new Intl.DateTimeFormat(locale === 'bn' ? 'bn-BD' : 'en-IN', {
    day: 'numeric',
    month: 'short',
    year: 'numeric',
    timeZone: 'Asia/Dhaka',
  });
  const headers = [
    t.place,
    labels.state,
    labels.cost,
    labels.next,
    a.views + ' (' + labels.reportPeriod + ')',
    a.inquiries,
    labels.answered,
    a.visits,
    a.attended,
    a.reveals,
    a.minutes + ' (' + labels.minuteUnit + ')',
  ];
  const rows = entries.map(({ row, state, due, metric: m }) => {
    const next = due ? fill(labels[due.kind], { date: dates.format(due.at) }) : '';
    return [
      row.name,
      t[state],
      row.amount,
      next,
      m?.views,
      m?.inquiries,
      m?.answered,
      m?.visits,
      m?.attended,
      m?.reveals,
      m?.minutes,
    ];
  });
  return (
    '\uFEFF' + [headers, ...rows].map((row) => row.map(csvCell).join(',')).join('\r\n') + '\r\n'
  );
}

export function downloadPortfolio(csv: string) {
  const url = URL.createObjectURL(new Blob([csv], { type: 'text/csv;charset=utf-8' }));
  try {
    const link = document.createElement('a');
    link.href = url;
    link.download = 'FindSpace-30d.csv';
    link.click();
  } finally {
    // Give the browser time to begin the download before releasing the in-memory file.
    window.setTimeout(() => URL.revokeObjectURL(url), 30_000);
  }
}
