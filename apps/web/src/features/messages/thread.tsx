'use client';

import dynamic from 'next/dynamic';
import Link from 'next/link';
import { useCallback, useEffect, useLayoutEffect, useRef, useState } from 'react';
import type { Thread as ThreadData } from '@findspace/contracts';
import {
  ArrowLeft,
  Ban,
  CalendarCheck,
  CalendarPlus,
  Ellipsis,
  ExternalLink,
  Flag,
  ImageOff,
} from 'lucide-react';
import { fill, formatDay, formatYear } from '@findspace/i18n/format';
import { Button } from '@findspace/ui/button';
import { MenuAction, MenuLink, MenuPopover } from '@findspace/ui/menu-popover';
import { Skeleton } from '@findspace/ui/skeleton';
import { toast } from '@findspace/ui/toast';
import { ProfileAvatar } from '@/components/profile-avatar';
import { WhatsAppMark } from '@/components/whatsapp-mark';
import { ListingPhoto } from '@/features/listing/listing-photo';
import { samplePhoto } from '@/features/listing/sample-photo';
import { ApiError, newIdempotencyKey } from '@/lib/api';
import { Bubble } from './bubble';
import { Composer } from './composer';
import {
  answerVisit,
  fetchThread,
  inbox,
  markRead,
  problemText,
  reply,
  setBlocked,
  suggestVisit,
} from './messages-api';
import type { MessagesProps } from './messages-page';
import { PlacePane } from './place-pane';
import { PlaceStrip } from './place-strip';
import { placeName } from './place-name';
import { refreshUnread } from './unread';
import type { VisitActions } from './visit-card';
import { mergeHistory } from './visit-history';
import { visitCalendar } from './calendar';
import { visitTime } from './visit-words';
import { writeOnWhatsApp } from './whatsapp';

const VisitPicker = dynamic(() => import('./visit-picker').then((m) => m.VisitPicker));

/** An answer shows up within this long while the conversation is open and on screen. */
const LOOK_EVERY = 10_000;

interface Outgoing {
  key: string;
  text: string;
  at: string;
  failed: string | null;
}

const dayOf = (at: string) =>
  new Intl.DateTimeFormat('en-CA', { timeZone: 'Asia/Dhaka' }).format(new Date(at));

/** "Today", "Yesterday" or the date, for a day as "YYYY-MM-DD" in Dhaka. */
function dayName(day: string, { t, locale }: MessagesProps): string {
  const now = Date.now();
  if (day === dayOf(new Date(now).toISOString())) return t.today;
  if (day === dayOf(new Date(now - 86_400_000).toISOString())) return t.yesterday;
  return formatDay(day, locale);
}

/** One conversation: who it is with and about which place, the messages, and the writing line. */
export function Thread({ id, userId, data }: { id: string; userId: string; data: MessagesProps }) {
  const { t, locale, words } = data;
  const [thread, setThread] = useState<ThreadData>();
  const [outgoing, setOutgoing] = useState<Outgoing[]>([]);
  const [failed, setFailed] = useState(false);
  const [attempt, setAttempt] = useState(0);
  const revision = useRef(0);
  const [missing, setMissing] = useState(false);
  const [picking, setPicking] = useState(false);
  const [now, setNow] = useState(() => Date.now());
  const [busy, setBusy] = useState(false);
  const end = useRef<HTMLDivElement>(null);
  const count = (thread?.messages.at(-1)?.id ?? 0) + ':' + outgoing.length;

  const accept = useCallback(
    (next: ThreadData) => {
      if (inbox.get().owner !== userId) return;
      revision.current++;
      setFailed(false);
      setThread((previous) => {
        if (!previous || previous.id !== next.id || !next.hasEarlier) return next;
        const cut = previous.messages.findIndex((m) => m.id === next.messages[0]?.id);
        return cut <= 0
          ? next
          : {
              ...next,
              hasEarlier: previous.hasEarlier ?? false,
              messages: mergeHistory(previous.messages.slice(0, cut), next.messages),
            };
      });
      setNow(Date.now());
      // Keep only the preview in the shared list, never the full message history.
      const { id: threadId, role, place, whatsapp, with: person, last, blocked } = next;
      const preview = {
        id: threadId,
        role,
        place,
        whatsapp,
        with: person,
        last,
        blocked,
        unread: 0,
      };
      inbox.update((page) => ({
        ...page,
        conversations: [preview, ...page.conversations.filter((row) => row.id !== threadId)].sort(
          (a, b) => Date.parse(b.last?.at ?? '') - Date.parse(a.last?.at ?? ''),
        ),
      }));
    },
    [userId],
  );

  useEffect(() => {
    const stop = new AbortController();
    let running = false;
    const look = async () => {
      if (running || document.visibilityState !== 'visible') return;
      const start = revision.current;
      running = true;
      try {
        const next = await fetchThread(id, stop.signal);
        if (stop.signal.aborted || start !== revision.current || inbox.get().owner !== userId)
          return;
        accept(next);
        if (next.unread > 0) void markRead(id).then(refreshUnread, () => undefined);
      } catch (error) {
        if (stop.signal.aborted || start !== revision.current) return;
        if (error instanceof ApiError && error.code === 'NOT_FOUND') setMissing(true);
        else setFailed(true);
      } finally {
        running = false;
      }
    };
    window.addEventListener('online', look);
    void look();
    const timer = setInterval(() => void look(), LOOK_EVERY);
    document.addEventListener('visibilitychange', look);
    return () => {
      stop.abort();
      window.removeEventListener('online', look);
      clearInterval(timer);
      document.removeEventListener('visibilitychange', look);
    };
  }, [id, userId, attempt, accept]);

  // The newest message is what people came for.
  useLayoutEffect(() => {
    const box = end.current?.parentElement;
    if (box) box.scrollTop = box.scrollHeight;
  }, [count]);

  const send = (text: string, key = newIdempotencyKey()) => {
    const entry = { key, text, at: new Date().toISOString(), failed: null };
    setOutgoing((all) => [...all.filter((item) => item.key !== key), entry]);
    reply(id, text, key).then(
      (next) => {
        setOutgoing((all) => all.filter((item) => item.key !== key));
        accept(next);
      },
      (error: unknown) =>
        setOutgoing((all) =>
          all.map((item) =>
            item.key === key ? { ...item, failed: problemText(error, t.problems) } : item,
          ),
        ),
    );
  };

  if (missing) return <p className="p-8 text-lg text-muted">{t.pick}</p>;
  if (failed && !thread)
    return (
      <div className="space-y-3 p-6">
        <p role="alert">{t.loadFailed}</p>
        <Button
          onClick={() => {
            setFailed(false);
            setAttempt((n) => n + 1);
          }}
        >
          {t.retry}
        </Button>
      </div>
    );
  if (!thread)
    return (
      <div role="status" className="grid content-start gap-4 p-5 md:p-7">
        <span className="sr-only">{t.loading}</span>
        <Skeleton className="h-14 w-72 max-w-full rounded-md" />
        <Skeleton className="mt-6 h-16 w-2/3 rounded-lg" />
        <Skeleton className="ml-auto h-16 w-1/2 rounded-lg" />
      </div>
    );

  const { place, blocked } = thread;
  const person = thread.with?.firstName[locale] ?? null;
  const name = placeName(place, words, locale);
  const days = thread.messages.reduce<[string, ThreadData['messages']][]>((groups, message) => {
    const day = dayOf(message.at);
    const latest = groups.at(-1);
    if (latest?.[0] === day) latest[1].push(message);
    else groups.push([day, [message]]);
    return groups;
  }, []);
  const act = (call: Promise<ThreadData>) => {
    setBusy(true);
    void call
      .then(
        (next) => {
          accept(next);
          setPicking(false);
        },
        (error: unknown) => toast(problemText(error, t.problems)),
      )
      .finally(() => setBusy(false));
  };
  const change = (block: boolean) => act(setBlocked(id, block));
  const open = !blocked && thread.with !== null;
  const actions: VisitActions | undefined = open
    ? {
        busy,
        renter: thread.role === 'renter',
        answer: (message, state) => act(answerVisit(id, message, state)),
        another: () => setPicking(true),
      }
    : undefined;
  const newest = thread.messages.at(-1);
  const seen =
    newest?.mine && thread.seenAt !== null && Date.parse(thread.seenAt) >= Date.parse(newest.at);
  const whatsapp = () =>
    void writeOnWhatsApp(place.id, fill(t.whatsappText, { place: name })).catch((error: unknown) =>
      toast(problemText(error, t.problems)),
    );
  const active = thread.activeVisit;
  const agreed = active?.visit;
  const file =
    active && agreed && open && place.shown
      ? visitCalendar(agreed.at, active.id, now, fill(t.visit.calendarTitle, { place: name }))
      : null;
  const soon = agreed && Date.parse(agreed.at) - now <= 24 * 60 * 60 * 1000;
  const canCheck = thread.role === 'renter' && agreed?.state === 'agreed';
  const canConfirm = thread.role === 'lister' && agreed?.state === 'recheck';

  return (
    <div className="grid h-full min-h-0 xl:grid-cols-[minmax(0,1fr)_20rem]">
      <section aria-label={person ?? t.gone} className="flex h-full min-h-0 min-w-0 flex-col">
        <header className="flex items-center gap-3 border-b border-line p-3 max-sm:gap-2.5 max-sm:px-2 max-sm:py-2 md:gap-4 md:px-6 md:py-3.5">
          <Link
            href={`/${locale}/messages`}
            aria-label={t.back}
            className="grid size-11 shrink-0 place-items-center rounded-full text-navy hover:bg-subtle lg:hidden"
          >
            <ArrowLeft aria-hidden="true" className="size-5" strokeWidth={1.7} />
          </Link>
          <span className="relative h-12 w-16 shrink-0 max-sm:size-11 md:h-14 md:w-20">
            <span className="absolute inset-0 overflow-hidden rounded-sm bg-tint-mist max-sm:hidden">
              {place.photoUrl ? (
                <ListingPhoto
                  src={samplePhoto(place.photoUrl)}
                  alt=""
                  unavailable=""
                  sizes="96px"
                />
              ) : (
                <ImageOff
                  aria-hidden="true"
                  className="absolute inset-0 m-auto size-5 text-muted"
                />
              )}
            </span>
            <span className="absolute -right-2 -bottom-1.5 size-8 rounded-full border-2 border-surface text-sm max-sm:inset-0 max-sm:size-11 max-sm:border-0">
              <ProfileAvatar name={person} path={thread.with?.avatarPath} />
            </span>
          </span>
          <div className="min-w-0 flex-1">
            <h1 className="truncate text-lg leading-tight font-medium text-ink">
              {person ?? t.gone}
              {person && (
                <span className="ml-2 text-sm font-normal text-muted max-sm:ml-0 max-sm:block">
                  {thread.role === 'renter' ? t.lister : t.renter}
                </span>
              )}
            </h1>
            <p className="truncate text-sm text-muted max-sm:hidden">
              {name}
              {thread.with && (
                <span className="max-md:hidden">
                  {' · '}
                  {fill(t.since, { year: formatYear(thread.with.sinceYear, locale) })}
                </span>
              )}
            </p>
          </div>
          {thread.whatsapp && (
            <button
              type="button"
              onClick={whatsapp}
              aria-label={t.whatsapp}
              title={t.whatsapp}
              className="grid size-11 shrink-0 place-items-center rounded-full border border-line-strong bg-surface hover:border-navy xl:hidden"
            >
              <WhatsAppMark />
            </button>
          )}
          {place.shown && (
            <Link
              href={`/${locale}/listing/${place.id}`}
              className="inline-flex min-h-11 items-center gap-1.5 text-sm font-medium text-navy underline-offset-4 hover:underline max-sm:hidden xl:hidden"
            >
              {t.seePlace}
              <ExternalLink aria-hidden="true" className="size-4" strokeWidth={1.6} />
            </Link>
          )}
          <MenuPopover
            trigger={
              <button
                type="button"
                aria-label={t.more}
                className="grid size-11 shrink-0 place-items-center rounded-full text-muted hover:bg-subtle"
              >
                <Ellipsis aria-hidden="true" className="size-5" />
              </button>
            }
          >
            {place.shown && (
              <MenuLink>
                <Link href={`/${locale}/listing/${place.id}`}>
                  <ExternalLink aria-hidden="true" className="text-navy" strokeWidth={1.75} />
                  {t.seePlace}
                </Link>
              </MenuLink>
            )}
            <MenuLink>
              <Link href={`/${locale}/help?listing=${place.id}#report`}>
                <Flag aria-hidden="true" className="text-navy" strokeWidth={1.75} />
                {t.report}
              </Link>
            </MenuLink>
            {blocked !== 'them' && (
              <MenuAction onSelect={() => change(blocked !== 'you')}>
                <Ban aria-hidden="true" className="text-accent" strokeWidth={1.75} />
                {blocked === 'you' ? t.unblock : t.block}
              </MenuAction>
            )}
          </MenuPopover>
        </header>

        <PlaceStrip place={place} name={name} locale={locale} seePlace={t.seePlace} />

        {active && agreed && Date.parse(agreed.at) > now && open && place.shown && (
          <div className="flex flex-wrap items-center gap-x-3 gap-y-1 border-b border-line bg-tint-mint px-4 py-2 text-sm text-ink md:px-6">
            <p className="flex min-w-0 flex-[1_1_10rem] items-center gap-2">
              <CalendarCheck aria-hidden="true" className="size-5 shrink-0 text-fresh-ink" />
              <span>
                <span className="block">
                  {fill(t.visit.next, { when: visitTime(new Date(agreed.at), locale) })}
                </span>
                {agreed.state !== 'agreed' && (
                  <span className="block">{t.visit.state[agreed.state]}</span>
                )}
                {!soon && canCheck && <span className="block text-muted">{t.visit.soon}</span>}
              </span>
            </p>
            {file && (
              <a
                className="inline-flex min-h-11 items-center gap-1.5 rounded-sm px-2 font-medium text-navy underline underline-offset-4"
                href={'data:text/calendar;charset=utf-8,' + encodeURIComponent(file)}
                download="FindSpace-visit.ics"
                title={t.visit.calendarNote}
                aria-label={t.visit.calendar + ' · ' + t.visit.calendarNote}
              >
                <CalendarPlus aria-hidden="true" size={17} />
                {t.visit.calendar}
              </a>
            )}
            {soon && (canCheck || canConfirm) && (
              <div className="flex flex-wrap gap-2">
                <Button
                  size="md"
                  loading={busy}
                  onClick={() =>
                    act(answerVisit(id, active.id, canCheck ? 'recheck' : 'confirmed'))
                  }
                >
                  {canCheck ? t.visit.askAgain : t.visit.stillVacant}
                </Button>
                {canConfirm && (
                  <Button
                    size="md"
                    disabled={busy}
                    variant="secondary"
                    onClick={() => act(answerVisit(id, active.id, 'cancelled'))}
                  >
                    {t.visit.cancel}
                  </Button>
                )}
              </div>
            )}
          </div>
        )}

        <div className="min-h-0 flex-1 overflow-y-auto overscroll-contain bg-linear-160 from-tint-sky to-tint-mint px-4 py-5 md:px-6">
          {!place.shown && <p className="mb-5 text-center text-sm text-muted">{t.offSearch}</p>}
          {thread.hasEarlier && (
            <button
              type="button"
              disabled={busy}
              className="block mx-auto min-h-11 px-4 text-sm text-navy underline"
              onClick={() => {
                setBusy(true);
                void fetchThread(id, undefined, thread.messages[0]?.id)
                  .then(
                    (older) =>
                      setThread((current) =>
                        current?.id === older.id
                          ? {
                              ...current,
                              hasEarlier: older.hasEarlier ?? false,
                              messages: [...older.messages, ...current.messages],
                            }
                          : current,
                      ),
                    () => toast(t.loadFailed),
                  )
                  .finally(() => setBusy(false));
              }}
            >
              {t.earlier}
            </button>
          )}
          <div role="log" aria-label={t.thread}>
            {days.map(([day, messages]) => (
              <div key={day} className="mb-6">
                <p className="mx-auto mb-4 w-fit rounded-full bg-surface/80 px-3 py-1 text-xs text-ink">
                  {dayName(day, data)}
                </p>
                <ol className="grid gap-3">
                  {messages.map((message, i) => (
                    <Bubble
                      key={message.id}
                      message={message}
                      locale={locale}
                      t={t}
                      portrait={
                        !message.mine && (i === 0 || messages[i - 1]?.mine) ? (
                          <ProfileAvatar name={person} path={thread.with?.avatarPath} />
                        ) : null
                      }
                      seen={message === newest && seen === true}
                      actions={actions}
                      now={now}
                    />
                  ))}
                </ol>
              </div>
            ))}
            {outgoing.length > 0 && (
              <ol className="grid gap-3">
                {outgoing.map((item) => (
                  <Bubble
                    key={item.key}
                    now={now}
                    message={{
                      text: item.text,
                      visit: null,
                      at: item.at,
                      mine: true,
                      warnings: [],
                    }}
                    locale={locale}
                    t={t}
                    note={
                      item.failed ? (
                        <span role="alert" className="text-accent">
                          {item.failed}{' '}
                          <button
                            type="button"
                            className="min-h-11 font-medium underline underline-offset-4"
                            onClick={() => send(item.text, item.key)}
                          >
                            {t.resend}
                          </button>
                        </span>
                      ) : (
                        t.sending
                      )
                    }
                  />
                ))}
              </ol>
            )}
          </div>
          <div ref={end} />
        </div>

        <footer className="flex min-h-0 flex-col border-t border-line p-3 pb-[max(0.75rem,env(safe-area-inset-bottom))] md:px-6 md:py-4">
          {!open ? (
            <p className="py-2 text-[15px] text-muted">
              {blocked === 'you' ? t.blockedByYou : blocked ? t.blockedByThem : t.goneNote}
              {blocked === 'you' && (
                <button
                  type="button"
                  onClick={() => change(false)}
                  className="ml-3 min-h-11 font-medium text-navy underline underline-offset-4"
                >
                  {t.unblock}
                </button>
              )}
            </p>
          ) : picking ? (
            <VisitPicker
              busy={busy}
              locale={locale}
              t={t.visit}
              onClose={() => setPicking(false)}
              onPick={(at) => act(suggestVisit(id, at, newIdempotencyKey()))}
            />
          ) : (
            <>
              <Composer
                onSend={send}
                onVisit={() => setPicking(true)}
                quick={newest?.mine ? [] : t.quick[thread.role]}
                t={t}
              />
              <p className="mt-2 text-xs text-muted max-lg:[@media(max-height:560px)]:hidden">
                {t.rule}
              </p>
            </>
          )}
        </footer>
      </section>
      <PlacePane thread={thread} name={name} locale={locale} t={t}>
        {open && place.shown && (
          <Button size="md" variant="secondary" onClick={() => setPicking(true)}>
            <CalendarPlus aria-hidden="true" strokeWidth={1.7} />
            {agreed ||
            thread.messages.some(
              (m) => m.visit?.state === 'asked' && !m.visit.answer && Date.parse(m.visit.at) > now,
            )
              ? t.visit.another
              : t.visit.suggest}
          </Button>
        )}
        {thread.whatsapp && (
          <Button size="md" variant="secondary" onClick={whatsapp}>
            <WhatsAppMark />
            {t.whatsapp}
          </Button>
        )}
      </PlacePane>
    </div>
  );
}
