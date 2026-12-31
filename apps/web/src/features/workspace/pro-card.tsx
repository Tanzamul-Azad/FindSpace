import type { WorkspaceProps } from './workspace-page';

import { useEffect, useState } from 'react';
import { ProInterest } from '@findspace/contracts';
import { api } from '@/lib/api';

const path = '/v1/me/pro-interest';
export function ProCard({
  t,
  inspect,
}: {
  t: WorkspaceProps['t'];
  inspect: (() => void) | undefined;
}) {
  const [interested, setInterested] = useState<boolean>();
  const [busy, setBusy] = useState(false);
  const [failed, setFailed] = useState(false);
  useEffect(() => {
    const controller = new AbortController();
    void api(path, { schema: ProInterest, fresh: true, signal: controller.signal }).then(
      (data) => setInterested(data.interested),
      () => {
        if (!controller.signal.aborted) setFailed(true);
      },
    );
    return () => controller.abort();
  }, []);
  async function change() {
    if (busy) return;
    setBusy(true);
    try {
      const next = await api(path, {
        schema: ProInterest,
        fresh: true,
        ...(failed ? {} : { method: 'POST', body: { interested: !interested } }),
      });
      setInterested(next.interested);
      setFailed(false);
    } catch {
      setFailed(true);
    } finally {
      setBusy(false);
    }
  }
  return (
    <section
      id="pro"
      aria-labelledby="pro-title"
      className="mt-12 grid scroll-mt-24 min-w-0 gap-5 rounded-lg bg-accent px-5 text-on-midnight py-6 md:px-8 md:py-7"
    >
      <div>
        <p className="text-sm text-on-midnight/75">
          {t.proLabel} · {t.soon}
        </p>
        <h2 id="pro-title" className="mt-1 text-2xl tracking-tight">
          {t.proTitle}
        </h2>
      </div>
      <div className="grid gap-5 border-y border-on-midnight/25 py-5 text-[15px] sm:grid-cols-2">
        {(
          [
            [t.availableTools, t.freeTools],
            [t.plannedTools, t.proTools],
          ] as const
        ).map(([title, items]) => (
          <div key={title}>
            <h3 className="font-semibold">{title}</h3>
            <ul className="mt-2 list-disc space-y-1 ps-5 text-on-midnight/90">
              {items.map((item) => (
                <li key={item}>{item}</li>
              ))}
            </ul>
            {inspect && title === t.availableTools && (
              <button
                type="button"
                className="mt-1 min-h-11 font-medium underline underline-offset-4"
                onClick={inspect}
              >
                {t.openInsights}
              </button>
            )}
          </div>
        ))}
      </div>
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div className="max-w-[48ch] text-[15px] text-on-midnight/90">
          <p>{t.proBody}</p>
          {interested && (
            <p role="status" className="mt-1 font-medium">
              {t.interestSaved}
            </p>
          )}
        </div>
        <button
          type="button"
          disabled={busy || (!failed && interested === undefined)}
          aria-pressed={interested}
          onClick={() => void change()}
          className="inline-flex min-h-11 items-center rounded-sm border border-transparent bg-canvas px-4 text-sm font-medium text-ink hover:bg-surface focus-visible:outline-canvas aria-pressed:bg-transparent aria-pressed:px-0 aria-pressed:text-on-midnight"
        >
          {failed ? t.retry : interested ? t.proNotified : t.proNotify}
        </button>
      </div>
      {failed && <p role="alert">{t.actionFailed}</p>}
    </section>
  );
}
