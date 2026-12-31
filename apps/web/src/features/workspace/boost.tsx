'use client';
import { useRef, useState } from 'react';
import { Boost, CheckoutResult } from '@findspace/contracts';
import { fill, formatNumber, formatTaka } from '@findspace/i18n/format';
import { api } from '@/lib/api';
import { primary, secondary } from './shared';
import type { WorkspaceProps } from './workspace-page';

export function BoostOptions({
  id,
  t,
  locale,
}: { id: string } & Pick<WorkspaceProps, 't' | 'locale'>) {
  const [info, setInfo] = useState<Boost>();
  const inFlight = useRef(false);
  const [busy, setBusy] = useState(false);
  const [failed, setFailed] = useState(false);
  const text = t.boost;
  const order = info?.order;
  const payable = order?.state === 'due' || order?.state === 'pending';
  const renew = payable ? info?.renewals.find((r) => r.days === order.days)?.checks : undefined;
  const path = '/v1/me/places/' + encodeURIComponent(id) + '/boost';
  async function update(action: 'refresh' | 'pay' | number) {
    if (inFlight.current) return;
    inFlight.current = true;
    setBusy(true);
    setFailed(false);
    try {
      if (action === 'pay') {
        const { url } = await api(path + '/pay', {
          schema: CheckoutResult,
          method: 'POST',
          body: { reference: order?.reference },
        });
        if (!url || new URL(url).protocol !== 'https:') throw Error();
        window.location.assign(url);
        return;
      }
      setInfo(
        await api(path, {
          schema: Boost,
          fresh: true,
          ...(action === 'refresh'
            ? {}
            : {
                method: 'POST',
                body: { days: action, reference: order?.reference ?? null, version: info?.version },
              }),
        }),
      );
    } catch {
      setFailed(true);
    } finally {
      inFlight.current = false;
      setBusy(false);
    }
  }
  const plan = ({ amount, days }: { amount: number; days: number }) =>
    fill(text.days, { days: formatNumber(days, locale), price: formatTaka(amount, locale) });
  return (
    <details
      className="rounded-lg border border-line-strong px-4 text-sm text-ink"
      onToggle={(e) => {
        if (e.currentTarget.open) void update('refresh');
      }}
    >
      <summary className="cursor-pointer py-3 font-medium text-navy">{text.title}</summary>
      <div aria-busy={busy} className="grid gap-3 pb-4">
        <details className="text-muted">
          <summary className="cursor-pointer py-3 font-medium text-navy">{text.terms}</summary>
          <p>{text.body}</p>
          <p className="mt-1">{text.frequency}</p>
        </details>
        {info && !info.selling && <p>{text.closed}</p>}
        {info && !info.eligible && (
          <p>{order?.state === 'paid' ? text.paidHidden : text.unavailable}</p>
        )}
        {order && (
          <div role="status" className="rounded-sm bg-tint-sky p-3 break-words">
            <p className="font-medium">
              {text[order.state]} · {plan(order)}
            </p>
            {order.endsAt && order.state === 'paid' && (
              <p>
                {fill(text.until, {
                  date: new Intl.DateTimeFormat(locale, {
                    dateStyle: 'medium',
                    timeStyle: 'short',
                    timeZone: 'Asia/Dhaka',
                  }).format(new Date(order.endsAt)),
                })}
              </p>
            )}
            {order.state === 'due' ? (
              <p className="mt-1 text-muted">{text.savedOnly}</p>
            ) : (
              <p className="mt-1 text-xs break-all">
                {order.receipt
                  ? text.receipt + ' ' + order.receipt
                  : text.reference + ' ' + order.reference}
              </p>
            )}
            {renew?.map((check) => (
              <p key={check} className="mt-2 font-medium text-accent">
                {text[check]}
              </p>
            ))}
          </div>
        )}
        {failed && <p role="alert">{t.actionFailed}</p>}
        <div className="flex flex-wrap gap-2">
          {info?.eligible &&
            !failed &&
            order?.state !== 'pending' &&
            order?.state !== 'paid' &&
            info.plans.map((p) => (
              <button
                type="button"
                key={p.days}
                className={order?.state === 'due' && order.days === p.days ? primary : secondary}
                disabled={busy}
                aria-pressed={order?.state === 'due' && order.days === p.days}
                onClick={() => void update(p.days)}
              >
                {plan(p)}
              </button>
            ))}
          {!failed && order?.state === 'due' && (
            <button
              type="button"
              className={secondary}
              disabled={busy}
              onClick={() => void update(0)}
            >
              {text.clear}
            </button>
          )}
          {!failed && info?.eligible && info.selling && order && payable && renew?.length === 0 && (
            <button
              type="button"
              className={primary}
              disabled={busy}
              onClick={() => void update('pay')}
            >
              {text.pay} · {formatTaka(order.amount, locale)}
            </button>
          )}
          {(failed ||
            order?.state === 'pending' ||
            order?.state === 'paid' ||
            !!renew?.length ||
            busy) && (
            <button
              type="button"
              disabled={busy}
              className={secondary}
              onClick={() => void update('refresh')}
            >
              {text.retry}
            </button>
          )}
        </div>
      </div>
    </details>
  );
}
