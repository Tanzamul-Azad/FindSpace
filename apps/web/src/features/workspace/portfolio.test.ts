import { expect, it } from 'vitest';
import { portfolioCsv } from './portfolio-export';
import { portfolio, selectPlaces, totals } from './portfolio';
import type { PlaceState } from './place-state';
const now = Date.parse('2026-12-31T03:00:00Z');
const days = (offset: number) => new Date(now + offset * 86_400_000).toISOString();
const item = (id: string, state: PlaceState = 'live', confirmed = -1, staff = 50) => ({
  row: { id, name: 'Seat', amount: '৳৪,০০০', confirmedAt: days(confirmed) },
  state,
  place: { evidenceUntil: days(staff) },
});
const metric = (listing: string, inquiries = 0, answered = 0, views = 0) => ({
  listing,
  inquiries,
  answered,
  views,
  minutes: null,
  visits: 0,
  attended: 0,
  reveals: 0,
});

it('distinguishes staff review from vacancy reminders at their exact thresholds', () => {
  const entries = portfolio(
    [
      item('later'),
      item('renew', 'live', -12),
      item('staff', 'live', -1, 7),
      item('rented', 'rented', -13, 1),
      item('fix', 'sentBack'),
    ],
    [],
    now,
  );
  expect(
    selectPlaces(entries, 'attention', 'priority').map((e) => [e.row.id, e.due?.kind]),
  ).toEqual([
    ['fix', undefined],
    ['renew', 'vacancy'],
    ['staff', 'staff'],
  ]);
  expect(selectPlaces(entries, 'live', 'priority')).toHaveLength(3);
});

it('uses the earliest deadline and never implies the owner can renew a staff check', () => {
  const [first, second] = portfolio(
    [item('staff', 'live', -12, 1), item('vacancy', 'live', -13, 4)],
    [],
    now,
  );
  expect(first?.due?.kind).toBe('staff');
  expect(second?.due?.kind).toBe('vacancy');
});
it('weights replies by real conversations, ignoring unknown and foreign metrics', () => {
  const entries = portfolio(
    [item('one'), item('two'), item('missing')],
    [metric('one', 1, 1, 7), metric('two', 9, 2, 3), metric('other', 77, 77, 102)],
    now,
  );
  expect(totals(entries)).toEqual({ views: 10, inquiries: 10, visits: 0, covered: 2, reply: 30 });
  expect(selectPlaces(entries, 'unanswered', 'priority').map((e) => e.row.id)).toEqual(['two']);
  expect(selectPlaces(entries, 'all', 'inquiries').map((e) => e.row.id)).toEqual([
    'two',
    'one',
    'missing',
  ]);
  expect(entries[0]?.row.id).toBe('one');
});

it('places measured zeros ahead of missing values and never invents a zero reply rate', () => {
  const entries = portfolio([item('missing'), item('zero')], [metric('zero')], now);
  expect(selectPlaces(entries, 'all', 'views')[0]?.row.id).toBe('zero');
  expect(totals(entries).reply).toBeNull();
  expect(totals(selectPlaces(entries, 'unanswered', 'priority')).covered).toBe(0);
});

it.each(['en', 'bn'] as const)(
  'exports a localised working set with missing data blank and no contacts (%s)',
  async (locale) => {
    const { workspace } = (
      await import(`../../../../../packages/i18n/messages/site.${locale}.json`)
    ).default;
    const { portfolio: labels } = (
      await import(`../../../../../packages/i18n/messages/${locale}.json`)
    ).default;
    const risky = item('private-account-id');
    risky.row.name = '  =1,"quoted"';
    const entries = portfolio(
      [risky, item('two'), item('filtered', 'rented')],
      [metric('two', 4, 1, 5)],
      now,
    );
    const csv = portfolioCsv(selectPlaces(entries, 'live', 'priority'), {
      labels,
      locale,
      t: workspace,
    });
    expect(csv.startsWith('\uFEFF')).toBe(true);
    const lines = csv.trimEnd().split('\r\n');
    expect(lines).toHaveLength(3);
    expect(lines[0]).toContain(labels.answered);
    expect(csv).toContain(`"'  =1,""quoted"""`);
    expect(csv).not.toContain('private-account-id');
    expect(csv).toContain(',5,4,1,0,0,0,');
    expect(lines.find((line) => line.includes('quoted'))).toMatch(/,{7}$/);
  },
);
