import type { Inbox } from '@findspace/contracts';

/** Newer data wins if a reply moved a conversation across the boundary during a fetch. */
export function appendPage(current: Inbox, older: Inbox): Inbox {
  const ids = new Set(current.conversations.map((row) => row.id));
  return {
    conversations: [
      ...current.conversations,
      ...older.conversations.filter((row) => !ids.has(row.id)),
    ],
    nextCursor: older.nextCursor,
  };
}

/** A poll only replaces the newest page. If an entire page arrived, restart at that boundary. */
export function refreshHead(current: Inbox, head: Inbox): Inbox {
  if (!head.nextCursor || current.conversations.length <= head.conversations.length) return head;
  const visible = new Set(head.conversations.map((row) => row.id));
  if (!current.conversations.some((row) => visible.has(row.id))) return head;
  return appendPage(head, current);
}
