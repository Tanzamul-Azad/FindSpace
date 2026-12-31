'use client';

import { useRef, useState, type FormEvent } from 'react';
import { ArrowUpRight } from 'lucide-react';
import type { AdCreative, AdvertisingProposal } from '@findspace/contracts';
import { fill } from '@findspace/i18n/format';
import { Button } from '@findspace/ui/button';
import { Field, TextInput } from '@findspace/ui/field';
import { useHydrated } from '@/lib/use-hydrated';
import { useSession } from '@/features/auth/session';
import type { Dictionary } from '@/i18n/dictionary';
import { api, ApiError } from '@/lib/api';
import { useIdempotencyKey } from '@/lib/use-idempotency-key';
import { CreativeFields, type Placement } from './ad-creative';
import { cleanCreative } from './creative-rules';
import { receipt } from './receipt';
import { Sent } from './sent';

export function AdvertisingForm({
  t,
  messages,
}: {
  t: Dictionary['advertise'];
  messages: Pick<Dictionary['help']['write'], 'errorPrefix' | 'sending' | 'offline' | 'failed'>;
}) {
  const [placement, setPlacement] = useState<Placement>('guide');
  const [kind, setKind] = useState<AdCreative['kind']>('text');
  const [fileBlocked, block] = useState(false);
  const blocked = fileBlocked || (kind === 'video' && placement === 'local');
  const hydrated = useHydrated();
  const user = useSession();
  const key = useIdempotencyKey();
  const pending = useRef(false);
  const [busy, setBusy] = useState(false);
  const [failed, setFailed] = useState<string>();
  const [sent, setSent] = useState<{ reference: string; email: string }>();
  const reset = () => {
    key.reset();
    setFailed(undefined);
  };

  const submit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (pending.current || sent || blocked) return;
    const fields = new FormData(event.currentTarget);
    const read = (name: keyof AdvertisingProposal) => String(fields.get(name) ?? '').trim();
    const raw = fields.get('format');
    if (raw !== 'image' && raw !== 'video' && raw !== 'text') {
      setFailed(t.localBlock);
      return;
    }
    const headline = String(fields.get('headline') ?? '').trim();
    const description = String(fields.get('description') ?? '').trim();
    if (
      !cleanCreative(headline) ||
      !cleanCreative(description) ||
      (raw !== 'text' && (!headline || description.length < 10))
    ) {
      setFailed(t.copyError);
      return;
    }
    const body: AdvertisingProposal = {
      creative: {
        kind: raw,
        headline,
        description,
        rights: fields.has('rights'),
        ...(raw === 'video' ? { seconds: Number(fields.get('seconds')) } : {}),
      },
      organization: read('organization'),
      name: read('name'),
      email: read('email'),
      area: read('area'),
      budget: read('budget'),
      placement: read('placement'),
      duration: read('duration'),
      proposal: read('proposal'),
    };
    if (!body.organization || !body.name || !body.area || body.proposal.length < 10) {
      setFailed(t.invalid);
      return;
    }
    pending.current = true;
    setBusy(true);
    setFailed(undefined);
    try {
      const result = await api('/v1/advertising-proposals', {
        method: 'POST',
        body,
        schema: receipt,
        idempotencyKey: key.get(),
      });
      setSent({ reference: result.reference, email: body.email });
    } catch (error) {
      if (error instanceof ApiError && error.code === 'VALIDATION') setFailed(t.invalid);
      else
        setFailed(
          error instanceof ApiError && error.code === 'OFFLINE'
            ? messages.offline
            : messages.failed,
        );
    } finally {
      pending.current = false;
      setBusy(false);
    }
  };

  if (sent)
    return (
      <Sent
        title={fill(t.done, { id: sent.reference })}
        again={t.again}
        onAgain={() => {
          reset();
          setSent(undefined);
          setPlacement('guide');
          block(false);
        }}
      >
        <p className="mt-2 wrap-anywhere text-muted">{fill(t.next, { to: sent.email })}</p>
      </Sent>
    );

  return (
    <form
      aria-busy={busy}
      onSubmit={submit}
      onChange={reset}
      className="rounded-lg bg-surface p-5 sm:p-8"
    >
      <h2 className="mb-5 text-2xl font-semibold tracking-tight">{t.formTitle}</h2>
      <fieldset disabled={busy} className="grid min-w-0 gap-4 sm:grid-cols-2">
        <Field label={t.organization} errorPrefix={messages.errorPrefix}>
          {(ids) => (
            <TextInput
              {...ids}
              name="organization"
              autoComplete="organization"
              required
              maxLength={100}
            />
          )}
        </Field>
        <Field label={t.name} errorPrefix={messages.errorPrefix}>
          {(ids) => <TextInput {...ids} name="name" autoComplete="name" required maxLength={80} />}
        </Field>
        <Field label={t.email} className="sm:col-span-2" errorPrefix={messages.errorPrefix}>
          {(ids) => (
            <TextInput
              {...ids}
              type="email"
              name="email"
              autoComplete="email"
              required
              defaultValue={user?.email ?? ''}
              maxLength={254}
            />
          )}
        </Field>
        <Field label={t.placement} errorPrefix={messages.errorPrefix}>
          {(ids) => (
            <select
              {...ids}
              name="placement"
              value={placement}
              onChange={(event) => setPlacement(event.currentTarget.value as Placement)}
              className="min-h-11 w-full rounded-sm border border-line-strong bg-surface px-2 text-base text-ink"
            >
              {(['local', 'guide', 'project'] as const).map((value) => (
                <option key={value} value={value}>
                  {t[value]}
                </option>
              ))}
            </select>
          )}
        </Field>
        <Field label={t.duration} errorPrefix={messages.errorPrefix}>
          {(ids) => (
            <select
              {...ids}
              name="duration"
              defaultValue="7"
              className="min-h-11 w-full rounded-sm border border-line-strong bg-surface px-2 text-base text-ink"
            >
              <option value="7">{t.week}</option>
              <option value="14">{t.fortnight}</option>
              <option value="30">{t.month}</option>
            </select>
          )}
        </Field>
        <CreativeFields
          kind={kind}
          setKind={setKind}
          t={t}
          placement={placement}
          prefix={messages.errorPrefix}
          block={block}
        />
        <Field label={t.area} errorPrefix={messages.errorPrefix}>
          {(ids) => <TextInput {...ids} name="area" required maxLength={80} />}
        </Field>
        <Field label={t.budget} optional={t.optional} errorPrefix={messages.errorPrefix}>
          {(ids) => <TextInput {...ids} name="budget" maxLength={50} />}
        </Field>
        <Field
          label={t.proposal}
          hint={t.hint}
          className="sm:col-span-2"
          errorPrefix={messages.errorPrefix}
        >
          {(ids) => (
            <textarea
              {...ids}
              name="proposal"
              rows={4}
              minLength={10}
              maxLength={600}
              required
              className="ui-input h-auto py-3"
            />
          )}
        </Field>
        <p className="text-sm text-muted sm:col-span-2">{t.policy}</p>
      </fieldset>
      {failed && (
        <p role="alert" className="mt-3 text-accent">
          {failed}
        </p>
      )}
      <Button
        block
        type="submit"
        className="mt-5"
        disabled={!hydrated || blocked}
        loading={busy}
        loadingText={messages.sending}
      >
        {t.send}
        <ArrowUpRight aria-hidden="true" />
      </Button>
    </form>
  );
}
