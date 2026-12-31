'use client';

import Link from 'next/link';
import { useState } from 'react';
import { Bell, BellOff } from 'lucide-react';
import type { Alert, AlertPauseDays, SessionUser } from '@findspace/contracts';
import { parseSearchQuery } from '@findspace/contracts';
import {
  fill,
  formatNumber,
  listFormat,
  formatShortDate,
  formatDhakaTime,
} from '@findspace/i18n/format';
import { Button } from '@findspace/ui/button';
import { Skeleton } from '@findspace/ui/skeleton';
import { toast } from '@findspace/ui/toast';
import { savedAlerts } from '@/features/saved/alerts-store';
import { changeDelivery, deleteAlert, fetchAlerts } from '@/features/saved/me-api';
import { useAlertPause } from '@/features/saved/use-alert-pause';
import { useUserResource } from '@/features/saved/user-resource';
import { searchSentence } from '@/features/search/search-sentence';
import { ApiError, newIdempotencyKey } from '@/lib/api';
import type { AccountProps } from './account-workspace';
import { Section } from './section';

/** Every alert the person turned on, each with the way to stop it. */
export function AlertsSection({ user, locale, text }: AccountProps & { user: SessionUser }) {
  const t = text.account.alerts;
  const alerts = useUserResource(savedAlerts, user.id);
  return (
    <Section ground="mint" title={t.title}>
      {alerts.status === 'failed' ? (
        <div role="alert" className="mt-1 flex flex-wrap items-center gap-3">
          <p>{t.notLoaded}</p>
          <Button variant="secondary" onClick={() => savedAlerts.follow(user.id)}>
            {text.account.retry}
          </Button>
        </div>
      ) : alerts.status !== 'ready' ? (
        <Skeleton className="mt-3 h-16 rounded-md" />
      ) : alerts.data.length === 0 ? (
        <p className="mt-1 max-w-[52ch] text-[17px] text-muted">{t.none}</p>
      ) : (
        <ul className="mt-2 divide-y divide-ink/15">
          {alerts.data.map((alert) => (
            <AlertRow key={alert.id} alert={alert} owner={user.id} text={text} locale={locale} />
          ))}
        </ul>
      )}
    </Section>
  );
}

function AlertRow({
  alert,
  owner,
  text,
  locale,
}: Pick<AccountProps, 'text' | 'locale'> & { alert: Alert; owner: string }) {
  const t = text.account.alerts;
  const a = text.sentence.search.alert;
  const paused = useAlertPause(alert.pausedUntil);
  const [busy, setBusy] = useState<AlertPauseDays | 'stop'>();
  const [error, setError] = useState('');
  const query = parseSearchQuery(Object.fromEntries(new URLSearchParams(alert.query)));
  const sentence = searchSentence(query, locale, text.sentence);
  const channels = [
    ...(alert.channels.sms ? [a.smsShort] : []),
    ...(alert.channels.email ? [a.emailShort] : []),
  ];
  const Icon = paused ? BellOff : Bell;
  const change = async (action: AlertPauseDays | 'stop') => {
    if (busy !== undefined) return;
    setBusy(action);
    setError('');
    try {
      const key = newIdempotencyKey();
      if (action === 'stop') {
        await deleteAlert(alert.id, key);
        if (savedAlerts.get().owner !== owner) return;
        savedAlerts.update((all) => all.filter(({ id }) => id !== alert.id));
        toast.success(t.stopped);
      } else {
        const state = await changeDelivery(alert, action, key);
        if (savedAlerts.get().owner !== owner) return;
        savedAlerts.update((all) =>
          all.map((item) =>
            item.id === alert.id && state.version > item.version ? { ...item, ...state } : item,
          ),
        );
        toast.success(action ? a.paused : t.resumed);
      }
    } catch (reason) {
      setError(t.failed);
      if (reason instanceof ApiError && [404, 409].includes(reason.status)) {
        try {
          const latest = await fetchAlerts();
          if (savedAlerts.get().owner !== owner) return;
          savedAlerts.update(() => latest.alerts);
          toast.success(t.refreshed);
          setError('');
        } catch {
          setError(t.failed);
        }
      }
    } finally {
      setBusy(undefined);
    }
  };
  const until = paused && alert.pausedUntil ? new Date(alert.pausedUntil) : null;
  const options: [AlertPauseDays, string][] = paused
    ? [[0, t.resume]]
    : [
        [7, t.week],
        [30, t.month],
      ];
  return (
    <li className="py-4">
      <div className="flex items-start gap-3">
        <Icon aria-hidden="true" className="mt-1 size-5 shrink-0 text-navy" strokeWidth={1.75} />
        <div className="min-w-0 flex-1">
          <Link
            href={`/${locale}/search?${alert.query}`}
            className="text-[17px] font-medium underline-offset-4 hover:underline"
          >
            {sentence}
          </Link>
          {alert.newPlaces.length > 0 && (
            <span className="ml-2 inline-block rounded-full bg-fresh-bg px-2.5 text-sm leading-6 text-fresh-ink">
              {fill(t.new, { n: formatNumber(alert.newPlaces.length, locale) })}
            </span>
          )}
          <p className="mt-1 text-sm text-muted">
            {fill(a.onDetail, {
              frequency: a[alert.frequency],
              channels: listFormat(locale).format(channels),
            })}
          </p>
          <p role="status" className="text-sm font-medium text-navy">
            {until &&
              fill(t.until, {
                date: formatShortDate(until, locale),
                time: formatDhakaTime(until, locale),
              })}
          </p>
        </div>
      </div>
      <div
        role="group"
        aria-label={sentence}
        className="mt-3 flex flex-wrap items-center gap-2 sm:ml-8"
      >
        {options.map(([days, label]) => (
          <Button
            key={days}
            size="md"
            variant="secondary"
            disabled={busy !== undefined}
            loading={busy === days}
            loadingText={label}
            onClick={() => void change(days)}
          >
            {label}
          </Button>
        ))}
        <button
          disabled={busy !== undefined}
          type="button"
          className="min-h-11 px-3 text-sm font-medium text-accent hover:underline"
          aria-label={fill(t.stopLabel, { search: sentence })}
          onClick={() => void change('stop')}
        >
          {t.stop}
        </button>
      </div>
      {error && (
        <p role="alert" className="mt-2 text-accent">
          {error}
        </p>
      )}
    </li>
  );
}
