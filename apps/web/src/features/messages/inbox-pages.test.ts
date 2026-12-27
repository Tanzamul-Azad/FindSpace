import { expect, it } from 'vitest';
import type { Conversation, Inbox } from '@findspace/contracts';
import { appendPage, refreshHead } from './inbox-pages';

function page(ids: string, nextCursor: string | null): Inbox {
  return {
    conversations: Array.from(ids, (id): Conversation => ({
      id,
      role: 'renter',
      place: { id, category: null, block: null, photoUrl: null, shown: false },
      with: null,
      whatsapp: false,
      blocked: null,
      last: null,
      unread: 0,
    })),
    nextCursor,
  };
}

it('keeps the newer preview and advances the cursor after an overlapping request', () => {
  const current = page('ab', 'b');
  const older = page('bc', 'c');
  older.conversations[0]!.unread = 2;
  expect(appendPage(current, older)).toEqual(page('abc', 'c'));
  expect(current).toEqual(page('ab', 'b'));
});

it('keeps the old tail and its cursor across a poll, including a reply from the tail', () => {
  expect(refreshHead(page('abcd', 'd'), page('da', 'a'))).toEqual(page('dabc', 'd'));
  expect(refreshHead(page('abcd', null), page('ea', 'a'))).toEqual(page('eabcd', null));
});

it('resets a stale cursor when the entire head has changed or the list shrinks', () => {
  const stale = page('abcd', 'd');
  expect(refreshHead(stale, page('xy', 'y'))).toEqual(page('xy', 'y'));
  expect(refreshHead(stale, page('a', null))).toEqual(page('a', null));
});
