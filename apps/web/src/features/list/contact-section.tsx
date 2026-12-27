'use client';

import { useId } from 'react';
import { CheckRow } from '@findspace/ui/choice';
import { cn } from '@findspace/ui/cn';
import { saveDraft, useDraft } from './draft';
import { input, NumberField } from './step-parts';
import type { ListText } from './step-types';
import { validAvailability } from './availability';

/** When the place is free, who is listing it, and how renters may reach them. */
export function ContactSection({
  t,
  tried,
  today,
}: {
  t: ListText;
  tried: boolean;
  today: string;
}) {
  const r = t.list.review;
  const draft = useDraft();
  const id = useId();
  const showDateError = tried && !validAvailability(draft.available, today);
  const time = (name: 'callFrom' | 'callTo', label: string) => (
    <label className="block text-[15px] font-medium">
      {label}
      <input
        type="time"
        name={name}
        className={cn(input, 'mt-2 font-normal')}
        value={draft[name]}
        onChange={(event) => saveDraft({ [name]: event.target.value })}
      />
    </label>
  );
  return (
    <div className="grid gap-3 md:grid-cols-2">
      <section aria-labelledby={`${id}-free`} className="min-w-0 rounded-xl bg-tint-sky p-5 md:p-6">
        <h2 id={`${id}-free`} className="text-[1.375rem] leading-snug tracking-[-0.02em]">
          {r.when}
        </h2>
        <div className="mt-3 grid items-end gap-4 min-[420px]:grid-cols-2 md:max-lg:grid-cols-1">
          <label className="block text-[15px] font-medium">
            {r.date}
            <input
              type="date"
              name="available"
              min={today || undefined}
              aria-invalid={showDateError}
              aria-describedby={showDateError ? `${id}-date` : undefined}
              className={cn(input, 'mt-2 font-normal')}
              value={draft.available}
              onChange={(event) => saveDraft({ available: event.target.value })}
            />
          </label>
          <NumberField
            label={r.minStay}
            max={60}
            value={draft.minStayMonths}
            onChange={(minStayMonths) => saveDraft({ minStayMonths: minStayMonths || null })}
          />
        </div>
        {showDateError && (
          <p id={`${id}-date`} className="mt-2 text-[15px] text-accent">
            {draft.available ? r.dateInvalid : r.dateMissing}
          </p>
        )}
        <fieldset className="mt-6" aria-describedby={`${id}-right`}>
          <legend className="text-[15px] font-medium">{r.right}</legend>
          {(['owner', 'agent'] as const).map((option) => (
            <label key={option} className="flex min-h-12 cursor-pointer items-center gap-3">
              <input
                type="radio"
                className="size-5 accent-navy"
                checked={draft.authority === option}
                name="authority"
                onChange={() => saveDraft({ authority: option })}
              />
              {r[option]}
            </label>
          ))}
          <p
            id={`${id}-right`}
            className={cn('text-[15px]', tried && !draft.authority ? 'text-accent' : 'text-muted')}
          >
            {tried && !draft.authority
              ? t.list.required
              : draft.authority === 'agent'
                ? r.permission
                : r.rightHint}
          </p>
        </fieldset>
      </section>
      <section
        aria-labelledby={`${id}-reach`}
        className="min-w-0 rounded-xl border border-line bg-surface p-5 md:p-6"
      >
        <h2 id={`${id}-reach`} className="text-[1.375rem] leading-snug tracking-[-0.02em]">
          {r.contact}
        </h2>
        <p className="mt-1 mb-3 text-[15px] text-muted">{r.contactHint}</p>
        <CheckRow
          checked={draft.reveal}
          onChange={(reveal) =>
            saveDraft(reveal ? { reveal } : { reveal, whatsapp: false, callFrom: '', callTo: '' })
          }
        >
          {r.reveal}
        </CheckRow>
        {draft.reveal && (
          <div className="motion-feedback">
            <CheckRow checked={draft.whatsapp} onChange={(whatsapp) => saveDraft({ whatsapp })}>
              {r.whatsapp}
            </CheckRow>
            <p className="mt-3 text-[15px]">{r.call}</p>
            <div className="mt-2 grid grid-cols-2 gap-4">
              {time('callFrom', r.callFrom)}
              {time('callTo', r.callTo)}
            </div>
          </div>
        )}
      </section>
    </div>
  );
}
