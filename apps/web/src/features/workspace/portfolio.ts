import type { OwnerPerformance } from '@findspace/contracts';
import { leavesSearch, needsOwner, type PlaceState } from './place-state';
import type { Unit } from './unit';

export type Source = {
  row: Pick<Unit, 'id' | 'name' | 'amount' | 'confirmedAt'>;
  state: PlaceState;
  place: { evidenceUntil?: string | null | undefined };
};
export const scopes = ['all', 'attention', 'live', 'unanswered'] as const;
export const orders = ['priority', 'views', 'inquiries', 'visits'] as const;
export type Scope = (typeof scopes)[number];
export type Order = (typeof orders)[number];

const day = 86_400_000;
function upcoming({ row, place, state }: Source, now: number) {
  if (state !== 'live' || !row.confirmedAt) return null;
  const vacancy = leavesSearch(row.confirmedAt);
  const staff = place.evidenceUntil ? Date.parse(place.evidenceUntil) : Infinity;
  return staff <= vacancy
    ? { kind: 'staff' as const, at: staff, soon: staff - now <= 7 * day }
    : { kind: 'vacancy' as const, at: vacancy, soon: vacancy - now <= 2 * day };
}

function urgency(state: PlaceState, soon: boolean, unanswered: number) {
  if (state === 'hidden' || state === 'sentBack') return 0;
  if (soon) return 1;
  if (unanswered) return 2;
  if (state === 'draft') return 3;
  return state === 'live' ? 4 : 5;
}

/** Join only the signed-in owner's inventory. Missing metrics are unknown, never zero. */
export function portfolio(items: Source[], data: OwnerPerformance, now: number) {
  const index = new Map(data.map((metric) => [metric.listing, metric]));
  return items.map(({ row, state, place }) => {
    const metric = index.get(row.id);
    const due = upcoming({ row, state, place }, now);
    const attention = needsOwner(state) || !!due?.soon;
    const unanswered = metric ? Math.max(0, metric.inquiries - metric.answered) : 0;
    const priority = urgency(state, !!due?.soon, unanswered);
    return { row, state, due, metric, attention, unanswered, priority };
  });
}
export type Entry = ReturnType<typeof portfolio>[number];

export function selectPlaces(entries: Entry[], scope: Scope, order: Order) {
  return entries
    .filter((item) => {
      switch (scope) {
        case 'all':
          return true;
        case 'attention':
          return item.attention;
        case 'live':
          return item.state === 'live';
        case 'unanswered':
          return item.unanswered > 0;
      }
    })
    .sort((a, b) => {
      if (order !== 'priority') return (b.metric?.[order] ?? -1) - (a.metric?.[order] ?? -1);
      return a.priority - b.priority || (a.due?.at ?? 0) - (b.due?.at ?? 0);
    });
}

/** Weight by conversations. Per-place medians and unique visitor counts cannot be added. */
export function totals(entries: Entry[]) {
  let views = 0,
    inquiries = 0,
    answered = 0,
    visits = 0,
    covered = 0;
  for (const { metric } of entries) {
    if (!metric) continue;
    views += metric.views;
    inquiries += metric.inquiries;
    answered += metric.answered;
    visits += metric.visits;
    covered++;
  }
  return {
    views,
    inquiries,
    visits,
    covered,
    reply: inquiries ? Math.round((100 * answered) / inquiries) : null,
  };
}
