'use client';
import { useState } from 'react';
import { adFormats, type AdCreative } from '@findspace/contracts';
import type { Dictionary } from '@/i18n/dictionary';
import { Field, TextInput } from '@findspace/ui/field';
import { MediaCheck } from './media-check';
import { cleanCreative } from './creative-rules';

type Copy = Dictionary['advertise'];
export type Placement = keyof Copy['spots'];

export function CreativeFields({
  t,
  placement,
  prefix,
  kind,
  setKind,
  block,
}: {
  t: Copy;
  placement: Placement;
  prefix: string;
  kind: AdCreative['kind'];
  setKind: (value: AdCreative['kind']) => void;
  block: (value: boolean) => void;
}) {
  const [headline, setHeadline] = useState('');
  const [descriptions, describe] = useState({ image: '', video: '' });
  const [length, setLength] = useState('15');
  const [media, setMedia] = useState(false);
  const video = kind === 'video';
  const allowed = !(video && placement === 'local');
  const visible = kind === 'text' ? '' : descriptions[kind];
  const valid = cleanCreative(headline) && cleanCreative(visible);
  return (
    <fieldset className="grid min-w-0 gap-4 sm:col-span-2">
      <legend className="mb-2 text-base font-medium">{t.brief}</legend>
      <div className="grid grid-cols-3 gap-2">
        {adFormats.map((f) => (
          <label
            key={f}
            className="flex min-h-12 cursor-pointer flex-wrap items-center justify-center gap-1 rounded-sm border border-line-strong px-1 py-2 text-center text-sm font-medium has-checked:border-navy has-checked:bg-tint-sky has-disabled:cursor-default has-disabled:text-muted"
          >
            <input
              type="radio"
              name="format"
              value={f}
              checked={kind === f}
              className="size-4 accent-navy"
              disabled={placement === 'local' && f === 'video'}
              onChange={() => {
                setKind(f);
                block(false);
                setMedia(false);
              }}
            />
            {t[f]}
          </label>
        ))}
      </div>
      <p className="text-sm text-muted">{t.spots[placement]}</p>
      {!allowed && (
        <p role="alert" className="text-accent">
          {t.localBlock}
        </p>
      )}
      <Field
        label={t.headline}
        hint={t.headlineHint}
        errorPrefix={prefix}
        {...(kind === 'text' && { optional: t.optional })}
      >
        {(ids) => (
          <TextInput
            {...ids}
            name="headline"
            value={headline}
            onChange={(e) => setHeadline(e.target.value)}
            maxLength={80}
            required={kind !== 'text'}
          />
        )}
      </Field>
      {kind !== 'text' && (
        <div className="grid min-w-0 gap-3" key={kind}>
          <p className="text-sm text-navy">{video ? t.videoSpec : t.imageSpec}</p>
          <MediaCheck
            kind={kind}
            t={t}
            describe={visible}
            report={(s) => {
              block(s === 'bad' || s === 'pending');
              setMedia(s === 'ready');
            }}
            seconds={(n) => setLength(String(n))}
          />
          {video && (
            <Field label={t.seconds} errorPrefix={prefix}>
              {(ids) => (
                <TextInput
                  {...ids}
                  type="number"
                  min={6}
                  max={30}
                  step={1}
                  name="seconds"
                  required
                  value={length}
                  readOnly={media}
                  onChange={(e) => setLength(e.target.value)}
                />
              )}
            </Field>
          )}
          <Field
            label={video ? t.caption : t.alt}
            hint={video ? t.captionHint : t.altHint}
            errorPrefix={prefix}
          >
            {(ids) => (
              <textarea
                {...ids}
                name="description"
                minLength={10}
                maxLength={video ? 400 : 160}
                required
                value={visible}
                onChange={(e) => describe({ ...descriptions, [kind]: e.target.value })}
                className="ui-input h-auto py-3"
                rows={3}
              />
            )}
          </Field>
          <label className="flex min-h-11 items-center gap-3 text-sm">
            <input className="size-5 shrink-0 accent-navy" name="rights" type="checkbox" required />
            {t.rights}
          </label>
        </div>
      )}
      {!valid && (
        <p role="alert" className="text-sm text-accent">
          {t.copyError}
        </p>
      )}
      <div className="min-w-0 rounded-md bg-tint-sky p-4 text-navy">
        <p className="flex flex-wrap items-center justify-between gap-2 text-sm">
          <span>
            {t.sample} · {t[kind]}
          </span>
          <strong>{t.sponsored}</strong>
        </p>
        <p className="mt-3 text-lg font-medium wrap-anywhere">
          {(valid && headline.trim()) || t.empty}
        </p>
        {valid && visible && (
          <p className="mt-1 text-sm whitespace-pre-wrap wrap-anywhere">{visible}</p>
        )}
        <p className="mt-3 text-xs text-muted">{t.checkPrivacy}</p>
      </div>
    </fieldset>
  );
}
