'use client';

import Link from 'next/link';
import { useState, useEffect, useCallback, useRef } from 'react';
import {
  Bell,
  MessageCircle,
  CalendarDays,
  Search,
  ClipboardCheck,
  House,
  RefreshCw,
  X,
} from 'lucide-react';
import { NoticeFeed, noticeKinds } from '@findspace/contracts';
import type { Locale } from '@findspace/i18n/locales';
import { formatDhakaTime, formatShortDate } from '@findspace/i18n/format';
import { Button, buttonStyles } from '@findspace/ui/button';
import { Skeleton } from '@findspace/ui/skeleton';
import { useSession } from '@/features/auth/session';
import type { Dictionary } from '@/i18n/dictionary';
import { api } from '@/lib/api';

type Props = { locale: Locale; t: Dictionary['activity'] };
type Action = 'read' | 'unread' | 'dismiss' | 'read_all';
const path = '/v1/me/notifications';
const icons = {
  message: MessageCircle,
  visit: CalendarDays,
  match: Search,
  review: ClipboardCheck,
  availability: House,
};
const actionStyle =
  'inline-flex min-h-11 items-center gap-2 rounded-sm px-2 text-sm font-medium text-navy hover:bg-subtle disabled:opacity-50';

export function Activity({ locale, t, signin }: Props & { signin: string }) {
  const user = useSession();
  if (user === undefined) return <Skeleton className="h-52 rounded-lg" />;
  if (!user)
    return (
      <Link
        className={buttonStyles()}
        href={
          '/' + locale + '/signin?next=' + encodeURIComponent('/' + locale + '/me/notifications')
        }
      >
        {signin}
      </Link>
    );
  return <Filters key={user.id} t={t} locale={locale} />;
}
function Filters({ locale, t }: Props) {
  const [kind, setKind] = useState('');
  const [unread, setUnread] = useState(false);
  const params = new URLSearchParams();
  if (kind) params.set('kind', kind);
  if (unread) params.set('unread', 'true');
  return (
    <>
      <div className="flex flex-wrap items-center gap-x-5 gap-y-2">
        <select
          className="h-12 max-w-full rounded-md border border-line-strong bg-surface px-3"
          aria-label={t.filter}
          value={kind}
          onChange={(e) => setKind(e.target.value)}
        >
          <option value="">{t.all}</option>
          {noticeKinds.map((k) => (
            <option value={k} key={k}>
              {t.types[k]}
            </option>
          ))}
        </select>
        <label className="inline-flex min-h-11 items-center gap-2">
          <input
            type="checkbox"
            checked={unread}
            className="size-5 accent-navy"
            onChange={(e) => setUnread(e.target.checked)}
          />
          {t.unread}
        </label>
      </div>
      <Feed
        key={params.toString()}
        query={params.toString()}
        locale={locale}
        t={t}
        unread={unread}
        all={!kind}
      />
    </>
  );
}

function Feed({
  locale,
  t,
  query,
  unread,
  all,
}: Props & { query: string; unread: boolean; all: boolean }) {
  const [feed, setFeed] = useState<NoticeFeed>();
  const [busy, setBusy] = useState(false);
  const [failed, setFailed] = useState(false);
  const pending = useRef<AbortController | null>(null);
  const load = useCallback(
    async (before?: number | null) => {
      if (pending.current) return;
      const ctrl = new AbortController();
      pending.current = ctrl;
      setBusy(true);
      setFailed(false);
      const params = new URLSearchParams(query);
      if (before) params.set('before', String(before));
      try {
        const page = await api(path + '?' + params.toString(), {
          schema: NoticeFeed,
          fresh: true,
          signal: ctrl.signal,
        });
        if (!ctrl.signal.aborted)
          setFeed((old) =>
            before && old ? { ...page, items: [...old.items, ...page.items] } : page,
          );
      } catch {
        if (!ctrl.signal.aborted) setFailed(true);
      } finally {
        if (!ctrl.signal.aborted) {
          setBusy(false);
          pending.current = null;
        }
      }
    },
    [query],
  );
  useEffect(() => {
    let mounted = true;
    queueMicrotask(() => {
      if (mounted) void load();
    });
    const refresh = () => {
      if (document.visibilityState === 'visible' && window.scrollY < 150) void load();
    };
    document.addEventListener('visibilitychange', refresh);
    return () => {
      mounted = false;
      pending.current?.abort();
      pending.current = null;
      document.removeEventListener('visibilitychange', refresh);
    };
  }, [load]);
  const submit = async (
    body: { id: number; action: Action } | { kind: (typeof noticeKinds)[number]; muted: boolean },
  ) => {
    if (pending.current) return;
    const ctrl = new AbortController();
    pending.current = ctrl;
    setBusy(true);
    setFailed(false);
    try {
      await api('kind' in body ? path + '/preferences' : path, {
        method: 'POST',
        body,
        schema: { safeParse: () => ({ success: true, data: true }) },
      });
      if (ctrl.signal.aborted) return;
      if ('kind' in body) {
        const { kind, muted } = body;
        setFeed(
          (old) =>
            old && {
              ...old,
              muted: muted
                ? [...new Set([...old.muted, kind])]
                : old.muted.filter((k) => k !== kind),
            },
        );
        return;
      }
      const { id, action } = body;
      setFeed(
        (old) =>
          old && {
            ...old,
            items: old.items.flatMap((item) => {
              if (item.id !== id && (action !== 'read_all' || item.id > id)) return [item];
              if (action === 'dismiss' || (unread && action !== 'unread')) return [];
              return [{ ...item, read: action !== 'unread' }];
            }),
          },
      );
    } catch {
      if (!ctrl.signal.aborted) setFailed(true);
    } finally {
      if (!ctrl.signal.aborted) {
        pending.current = null;
        setBusy(false);
      }
    }
  };
  const act = (id: number, action: Action) => submit({ id, action });
  const top = feed?.items[0];
  return (
    <div aria-busy={busy}>
      {feed && (
        <details className="mt-4 rounded-md border border-line bg-surface px-4">
          <summary className="min-h-11 cursor-pointer py-3 font-medium text-navy">
            {t.settings}
          </summary>
          <p className="max-w-prose text-sm text-muted">{t.hint}</p>
          <div className="grid gap-x-5 py-3 sm:grid-cols-2">
            {noticeKinds.map((kind) => (
              <label key={kind} className="flex min-h-11 items-center gap-3">
                <input
                  type="checkbox"
                  className="size-5 accent-navy"
                  disabled={busy}
                  checked={!feed.muted.includes(kind)}
                  onChange={(e) => void submit({ kind, muted: !e.target.checked })}
                />
                {t.types[kind]}
              </label>
            ))}
          </div>
        </details>
      )}
      <div className="my-3 flex flex-wrap items-center justify-between gap-1">
        <button className={actionStyle} disabled={busy} onClick={() => void load()}>
          <RefreshCw size={16} aria-hidden="true" />
          {t.refresh}
        </button>
        {all && top && (
          <button
            className={actionStyle}
            disabled={busy}
            onClick={() => void act(top.id, 'read_all')}
          >
            {t.allRead}
          </button>
        )}
      </div>
      {failed && (
        <p role="alert" className="mb-4 rounded-md bg-tint-sky p-3">
          {t.failed}
        </p>
      )}
      {!feed && !failed && <Skeleton className="h-44 rounded-lg" />}
      {feed && !top && !feed.next && (
        <div
          role="status"
          className="grid justify-items-center gap-3 rounded-lg bg-subtle p-10 text-center"
        >
          <Bell aria-hidden="true" />
          {t.empty}
        </div>
      )}
      <ul className="space-y-3">
        {feed?.items.map((item) => {
          const Icon = icons[item.kind];
          const date = new Date(item.at);
          const label = t.labels[item.kind];
          const href =
            item.kind === 'message' || item.kind === 'visit'
              ? '/messages/' + item.ref
              : item.kind === 'match'
                ? '/me#alerts'
                : '/host#listing-' + item.ref;
          return (
            <li
              className={
                'rounded-lg border border-line px-4 pt-4 pb-1 md:px-5 ' +
                (item.read ? 'bg-surface' : 'bg-tint-sky')
              }
              key={item.id}
            >
              <Link
                className="flex items-start gap-3 rounded-md"
                prefetch={false}
                href={'/' + locale + href}
                onClick={() => {
                  if (!item.read) void act(item.id, 'read');
                }}
              >
                <span className="grid size-11 shrink-0 place-items-center rounded-full bg-surface text-navy">
                  <Icon aria-hidden="true" size={22} />
                </span>
                <span className="grow">
                  <span
                    className={
                      'block text-lg leading-snug hover:underline ' +
                      (item.read ? '' : 'font-semibold')
                    }
                  >
                    {label}
                  </span>
                  <time dateTime={item.at} className="mt-1 block text-sm text-muted">
                    {formatShortDate(date, locale)} · {formatDhakaTime(date, locale)}
                    <span className="ml-2 inline-block text-xs tabular-nums" dir="ltr">
                      #{item.ref.slice(-5).toUpperCase()}
                    </span>
                  </time>
                </span>
                {!item.read && (
                  <span
                    className="mt-2 size-2.5 shrink-0 rounded-full bg-navy"
                    aria-hidden="true"
                  />
                )}
              </Link>
              <div className="mt-1 flex flex-wrap justify-end gap-1">
                <button
                  disabled={busy}
                  className={actionStyle}
                  onClick={() => void act(item.id, item.read ? 'unread' : 'read')}
                >
                  {item.read ? t.undo : t.read}
                </button>
                <button
                  disabled={busy}
                  className={actionStyle}
                  onClick={() => void act(item.id, 'dismiss')}
                >
                  <X size={16} aria-hidden="true" />
                  {t.dismiss}
                </button>
              </div>
            </li>
          );
        })}
      </ul>
      {feed?.next && (
        <Button
          variant="secondary"
          className="mt-5"
          disabled={busy}
          onClick={() => void load(feed.next)}
        >
          {t.older}
        </Button>
      )}
    </div>
  );
}
