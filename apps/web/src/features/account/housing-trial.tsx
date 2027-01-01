'use client';

import Link from 'next/link';
import { useEffect, useState, type FormEvent } from 'react';
import { areas, areaIds, categories, NoContent } from '@findspace/contracts';
import {
  HousingNeedAnswer,
  HousingNeedInput,
  HousingPortfolio,
} from '@findspace/contracts/housing-needs';
import { fill, formatNumber } from '@findspace/i18n/format';
import type { Locale } from '@findspace/i18n/locales';
import { Button } from '@findspace/ui/button';
import { Skeleton } from '@findspace/ui/skeleton';
import { toast } from '@findspace/ui/toast';
import type { Dictionary } from '@/i18n/dictionary';
import { api, ApiError } from '@/lib/api';
import { useIdempotencyKey } from '@/lib/use-idempotency-key';
import { Section } from './section';

type Props = {
  locale: Locale;
  t: Dictionary['housingTrial'];
  types: Dictionary['search']['type'];
  common: Pick<
    Dictionary['account'],
    'loading' | 'failed' | 'retry' | 'conflict' | 'saved' | 'notSaved'
  >;
};

const path = '/v1/me/housing-need';
function read(signal: AbortSignal) {
  return Promise.all([
    api(path, { schema: HousingNeedAnswer, fresh: true, signal }),
    api('/v1/me/housing-portfolio', { schema: HousingPortfolio, fresh: true, signal }),
  ]);
}
type Data = Awaited<ReturnType<typeof read>>;

export default function HousingTrial(props: Props) {
  const { common, t } = props;
  const [data, setData] = useState<Data | 'failed'>();
  const [revision, setRevision] = useState(0);
  const refresh = () => {
    setData(undefined);
    setRevision((n) => n + 1);
  };
  useEffect(() => {
    const ctl = new AbortController();
    read(ctl.signal).then(
      (result) => {
        if (!ctl.signal.aborted) setData(result);
      },
      () => {
        if (!ctl.signal.aborted) setData('failed');
      },
    );
    return () => ctl.abort();
  }, [revision]);
  if (!data)
    return (
      <Section title={t.title} ground="sky" anchor="housing-request">
        <div role="status" className="grid gap-4">
          <span className="sr-only">{common.loading}</span>
          <Skeleton className="h-5 w-3/4" />
          <div className="grid gap-4 sm:grid-cols-2">
            <Skeleton className="h-12" />
            <Skeleton className="h-12" />
          </div>
          <Skeleton className="h-24" />
          <Skeleton className="h-12 w-36" />
        </div>
      </Section>
    );
  if (data === 'failed')
    return (
      <Section title={t.title} ground="mist">
        <p role="alert">{common.failed}</p>
        <Button onClick={refresh}>{common.retry}</Button>
      </Section>
    );
  return <RequestForm {...props} data={data} refresh={refresh} />;
}

function RequestForm({
  locale,
  t,
  types,
  common,
  data,
  refresh,
}: Props & { data: Data; refresh: () => void }) {
  const [{ need, roommateBand, places }, portfolio] = data;
  const [flat, setFlat] = useState(need?.category === 'flat');
  const [busy, setBusy] = useState(false);
  const [problem, setProblem] = useState('');
  const [expired, setExpired] = useState(false);
  const saveKey = useIdempotencyKey(),
    removeKey = useIdempotencyKey();
  const number = (n: number) => formatNumber(n, locale);
  const date = (value: string) =>
    new Date(value).toLocaleString(locale, {
      dateStyle: 'medium',
      timeStyle: 'short',
      timeZone: 'Asia/Dhaka',
    });
  const [today] = useState(() => Date.now());
  const day = (offset: number) =>
    new Date(today + offset * 86400000).toLocaleDateString('sv-SE', { timeZone: 'Asia/Dhaka' });
  const link = (id: string) => '/' + locale + '/listing/' + encodeURIComponent(id);
  useEffect(() => {
    if (!need) return;
    const timer = setTimeout(
      () => setExpired(true),
      Math.max(0, Date.parse(need.expiresAt) - Date.now()),
    );
    return () => clearTimeout(timer);
  }, [need]);
  async function send(body: HousingNeedInput | null) {
    if (busy) return;
    setBusy(true);
    setProblem('');
    try {
      await api(body ? path : path + '/withdraw', {
        method: body ? 'PUT' : 'POST',
        schema: NoContent,
        idempotencyKey: body ? saveKey.get() : removeKey.get(),
        body: body ?? { expectedVersion: need?.version },
      });
      toast.success(body ? common.saved : t.withdrawn);
      refresh();
    } catch (error) {
      if (error instanceof ApiError && error.status === 409) {
        toast(common.conflict);
        refresh();
      } else {
        setProblem(common.notSaved);
        setBusy(false);
      }
    }
  }
  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const input = HousingNeedInput.safeParse({
      area: form.get('area'),
      category: form.get('category'),
      maxMonthly: Number(form.get('maxMonthly')),
      moveBy: form.get('moveBy'),
      owners: form.has('owners'),
      roommates: form.has('roommates'),
      expectedVersion: need?.version ?? 0,
    });
    if (!input.success) {
      setProblem(t.hint);
      return;
    }
    void send(input.data);
  }
  return (
    <>
      <Section title={t.title} anchor="housing-request" ground="sky">
        <p className="mt-2 max-w-prose text-sm leading-relaxed">{t.note}</p>
        {expired ? (
          <div role="status">
            <p>{t.expired}</p>
            <Button onClick={refresh}>{common.retry}</Button>
          </div>
        ) : (
          <>
            {need && (
              <p className="mt-3 font-medium">{fill(t.until, { time: date(need.expiresAt) })}</p>
            )}
            <form
              className="mt-5"
              onSubmit={submit}
              onChange={() => {
                saveKey.reset();
                setProblem('');
              }}
            >
              <fieldset disabled={busy} className="grid min-w-0 gap-4">
                <div className="grid gap-4 sm:grid-cols-2">
                  <label className="grid min-w-0 gap-1">
                    {t.area}
                    <select
                      className="ui-input"
                      name="area"
                      defaultValue={need?.area ?? ''}
                      required
                    >
                      <option value="" disabled>
                        {t.choose}
                      </option>
                      {[...areaIds]
                        .sort((a, b) => areas[a][locale].localeCompare(areas[b][locale], locale))
                        .map((id) => (
                          <option key={id} value={id}>
                            {areas[id][locale]}
                          </option>
                        ))}
                    </select>
                  </label>
                  <label className="grid min-w-0 gap-1">
                    {t.category}
                    <select
                      className="ui-input"
                      name="category"
                      defaultValue={need?.category}
                      onChange={(e) => setFlat(e.target.value === 'flat')}
                    >
                      {categories.map((c) => (
                        <option key={c} value={c}>
                          {types[c]}
                        </option>
                      ))}
                    </select>
                  </label>
                  <label className="grid min-w-0 gap-1">
                    {t.budget}
                    <input
                      className="ui-input"
                      type="number"
                      min={1}
                      max={1000000}
                      required
                      inputMode="numeric"
                      name="maxMonthly"
                      defaultValue={need?.maxMonthly}
                    />
                  </label>
                  <label className="grid min-w-0 gap-1">
                    {t.move}
                    <input
                      className="ui-input"
                      type="date"
                      min={day(0)}
                      max={day(90)}
                      required
                      name="moveBy"
                      defaultValue={need?.moveBy}
                    />
                  </label>
                </div>
                <div>
                  {(['owners', 'roommates'] as const).map((field) =>
                    field === 'roommates' && flat ? null : (
                      <label className="flex min-h-11 items-center gap-3" key={field}>
                        <input
                          type="checkbox"
                          className="size-5 shrink-0"
                          name={field}
                          defaultChecked={need?.[field] ?? false}
                        />
                        {t[field]}
                      </label>
                    ),
                  )}
                  <p className="text-sm">{t.hint}</p>
                </div>
                {problem && (
                  <p role="alert" className="font-medium">
                    {problem}
                  </p>
                )}
                <div className="flex flex-wrap gap-3">
                  <Button type="submit" loading={busy}>
                    {need ? t.update : t.save}
                  </Button>
                  {need && (
                    <Button type="button" variant="secondary" onClick={() => void send(null)}>
                      {t.withdraw}
                    </Button>
                  )}
                </div>
              </fieldset>
            </form>
            {need && (
              <div className="mt-5 grid gap-2 border-t border-line-strong pt-4" role="status">
                {need.roommates && (
                  <p>
                    {roommateBand
                      ? fill(t.group, { n: number(parseInt(roommateBand, 10)) })
                      : t.small}
                  </p>
                )}
                <h3 className="font-medium">{t.matches}</h3>
                {places.length ? (
                  <div className="flex flex-wrap gap-x-4">
                    {places.map((id, n) => (
                      <Link className="py-3 underline" key={id} href={link(id)}>
                        {fill(t.place, { n: number(n + 1) })}
                      </Link>
                    ))}
                  </div>
                ) : (
                  <p>{t.empty}</p>
                )}
              </div>
            )}
          </>
        )}
      </Section>
      {(portfolio.listed > 0 || portfolio.visits.length > 0 || portfolio.reviewable.length > 0) && (
        <Section ground="mist" title={t.portfolio}>
          <p>
            {fill(t.stats, {
              listed: number(portfolio.listed),
              visible: number(portfolio.visible),
            })}
          </p>
          {portfolio.visits.length > 0 && (
            <>
              <h3 className="mt-4 font-medium">{t.visits}</h3>
              <ul>
                {portfolio.visits.map((v) => (
                  <li key={v.listing + v.at} className="border-b border-line-strong py-3">
                    <time dateTime={v.at}>{date(v.at)}</time> · {v.listing} ·{' '}
                    {fill(t.bookings, { n: number(v.bookings) })}
                    {v.conflict && <strong className="block">{t.conflict}</strong>}
                  </li>
                ))}
              </ul>
            </>
          )}
          {portfolio.reviewable.length > 0 && (
            <p>{fill(t.review, { n: number(portfolio.reviewable.length) })}</p>
          )}
        </Section>
      )}
    </>
  );
}
