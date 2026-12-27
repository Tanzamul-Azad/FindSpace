import type { Message, Visit } from '@findspace/contracts';
import { it, expect } from 'vitest';
import { mergeHistory } from './visit-history';

const appointment = (id: number, state: Visit['state'], replyTo?: number): Message => ({
  id,
  at: '2026-12-28T03:00:00Z',
  mine: true,
  warnings: [],
  text: '',
  visit: { at: '2026-12-29T08:00:00Z', state, replyTo: replyTo ?? null, answer: !!replyTo },
});
it('updates just the original message across pages, using the last reply', () => {
  const old = [appointment(1, 'agreed'), appointment(2, 'agreed', 1)];
  const latest = [appointment(51, 'recheck', 1), appointment(52, 'cancelled', 1)];
  expect(mergeHistory(old, latest).map((m) => m.visit?.state)).toEqual([
    'cancelled',
    'agreed',
    'recheck',
    'cancelled',
  ]);
  expect(old[0]?.visit?.state).toBe('agreed');
});
it('retires superseded future visits while leaving past appointments reportable', () => {
  const past = appointment(1, 'confirmed');
  if (past.visit) past.visit.at = '2026-12-26T08:00:00Z';
  expect(
    mergeHistory([past, appointment(2, 'asked')], [appointment(60, 'asked')]).map(
      (m) => m.visit?.state,
    ),
  ).toEqual(['confirmed', 'changed', 'asked']);
});
