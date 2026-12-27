'use client';

import Link from 'next/link';
import { useParams } from 'next/navigation';
import { lazy, Suspense, useEffect, useRef, useState } from 'react';
import { ShieldCheck } from 'lucide-react';
import { Button, buttonStyles } from '@findspace/ui/button';
import { cn } from '@findspace/ui/cn';
import { PersonHero } from '@/components/person-hero';
import { useUserResource } from '@/features/saved/user-resource';
import student from '@/images/scenes/student.webp';
import { rememberPanel } from '@/lib/panels';
import { smoothly } from '@/lib/smoothly';
import { appendPage, refreshHead } from './inbox-pages';
import { InboxList } from './inbox-list';
import { InboxSkeleton } from './inbox-skeleton';
import { fetchInbox, inbox } from './messages-api';
import type { MessagesProps } from './messages-page';

const Thread = lazy(() => import('./thread').then(({ Thread }) => ({ default: Thread })));
const LOOK_EVERY = 30_000;

export default function InboxView({ data, userId }: { data: MessagesProps; userId: string }) {
  const { t, locale } = data;
  const params = useParams<{ id?: string }>();
  const {
    status,
    data: { conversations: rows, nextCursor },
  } = useUserResource(inbox, userId);
  const [more, setMore] = useState<'idle' | 'loading' | 'failed'>('idle');
  const pending = useRef<AbortController | null>(null);
  useEffect(() => () => pending.current?.abort(), []);

  async function loadMore() {
    if (!nextCursor || pending.current) return;
    const controller = new AbortController();
    pending.current = controller;
    setMore('loading');
    try {
      const page = await fetchInbox(nextCursor, controller.signal);
      if (controller.signal.aborted || inbox.get().owner !== userId) return;
      inbox.update((current) =>
        current.nextCursor === nextCursor ? appendPage(current, page) : current,
      );
      setMore('idle');
    } catch {
      if (!controller.signal.aborted) setMore('failed');
    } finally {
      pending.current = null;
    }
  }
  const [folded, setFolded] = useState(data.remembered === 'closed');
  const ready = status === 'ready';

  useEffect(() => {
    if (!ready) return;
    const controller = new AbortController();
    let running = false;
    const look = async () => {
      if (running || pending.current || document.visibilityState !== 'visible' || !navigator.onLine)
        return;
      const snapshot = inbox.get();
      running = true;
      try {
        const next = await fetchInbox(undefined, controller.signal);
        // An older poll must not replace a newly sent message or a different account's list.
        if (
          !pending.current &&
          !controller.signal.aborted &&
          snapshot.owner === userId &&
          inbox.get() === snapshot
        )
          inbox.update((current) => refreshHead(current, next));
      } catch {
        // Keep the last successful list until the next refresh.
      } finally {
        running = false;
      }
    };
    const timer = setInterval(look, LOOK_EVERY);
    window.addEventListener('online', look);
    document.addEventListener('visibilitychange', look);
    return () => {
      controller.abort();
      window.removeEventListener('online', look);
      document.removeEventListener('visibilitychange', look);
      clearInterval(timer);
    };
  }, [ready, userId]);

  if (status === 'failed') {
    return (
      <PersonHero title={t.loadFailed} lead={t.loadHelp} scene={student} alert>
        <Button variant="on-dark" onClick={() => inbox.follow(userId)}>
          {t.retry}
        </Button>
      </PersonHero>
    );
  }

  if (!ready) return <InboxSkeleton label={t.loading} />;
  if (!rows.length) {
    return (
      <PersonHero title={t.none} lead={t.noneBody} scene={student}>
        <Link className={buttonStyles({ variant: 'on-dark' })} href={`/${locale}/search`}>
          {t.find}
        </Link>
      </PersonHero>
    );
  }

  const open = params.id;
  return (
    <div
      // An open conversation needs the bottom of a phone for the writing line.
      data-bottom-bar={open ? 'none' : undefined}
      className={cn(
        'my-4 grid overflow-hidden rounded-lg border border-line-strong bg-surface md:my-6',
        'lg:h-[calc(100dvh-7.5rem)] lg:min-h-[32rem]',
        folded ? 'lg:grid-cols-[5.5rem_minmax(0,1fr)]' : 'lg:grid-cols-[23rem_minmax(0,1fr)]',
        // On a phone the conversation is the screen: edge to edge, right under the header.
        open &&
          'max-md:mx-[calc(50%-50vw)] max-md:my-0 max-md:h-[calc(100dvh-3.5rem)] max-md:rounded-none max-md:border-0 md:max-lg:h-[calc(100dvh-7.5rem)]',
      )}
    >
      <div className={cn('min-h-0 min-w-0 border-line lg:border-r', open && 'max-lg:hidden')}>
        <InboxList
          rows={rows}
          more={more}
          loadMore={nextCursor ? loadMore : null}
          current={open}
          folded={folded}
          onFold={() => {
            smoothly(() => setFolded(!folded));
            rememberPanel('inbox', folded ? 'open' : 'closed');
          }}
          data={data}
        />
      </div>
      <div className={cn('min-h-0 min-w-0', !open && 'max-lg:hidden')}>
        {open ? (
          <Suspense
            fallback={
              <div role="status" className="p-5">
                {t.loading}
              </div>
            }
          >
            <Thread key={open} id={open} userId={userId} data={data} />
          </Suspense>
        ) : (
          <div className="flex h-full flex-col justify-end bg-navy p-10 text-on-midnight xl:p-14">
            <ShieldCheck aria-hidden="true" className="size-12 text-sun" strokeWidth={1.2} />
            <h1 className="mt-5 max-w-[16ch] text-[2.75rem] leading-[1.08] tracking-[-0.035em] text-balance xl:text-[4rem] [&:lang(bn)]:leading-[1.3]">
              {t.pick}
            </h1>
            <p className="mt-4 max-w-[44ch] text-lg text-on-midnight-muted">{t.rule}</p>
          </div>
        )}
      </div>
    </div>
  );
}
