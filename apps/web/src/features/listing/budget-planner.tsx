'use client';
import { useId, useState } from 'react';
import { fill, formatTaka } from '@findspace/i18n/format';
import type { Locale } from '@findspace/i18n/locales';
import type { Dictionary } from '@/i18n/dictionary';
import { estimate, type Charges, type Estimates } from './budget';
import { formatTotal } from './format-total';

export function BudgetPlanner({
  charges,
  locale,
  t,
  c,
  from,
}: {
  charges: Charges;
  locale: Locale;
  t: Dictionary['detail']['planner'];
  c: Dictionary['detail']['cost'];
  from: string;
}) {
  const id = useId();
  const [input, setInput] = useState<Estimates>({});
  const plan = estimate(charges, input);
  const total = (value: number | null, partial: boolean) =>
    value === null ? c.unknown : formatTotal(value, partial, locale, from);
  function balance(delta: number, partial: boolean) {
    const amount = formatTaka(Math.abs(delta), locale);
    if (delta < 0) return fill(partial ? t.minimum : t.over, { amount });
    if (partial) return t.missing;
    return delta === 0 ? t.fits : fill(t.less, { amount });
  }
  return (
    <details className="mt-5 rounded-md border border-line bg-subtle px-4 print:hidden">
      <summary className="min-h-11 cursor-pointer py-3 font-medium text-navy">{t.title}</summary>
      <p className="text-sm text-muted">{t.note}</p>
      <div className="my-4 grid gap-3 sm:grid-cols-2">
        {(['budget', 'serviceCharge', 'utilitiesEstimate', 'advanceMonths'] as const).map((key) => {
          if (key !== 'budget' && charges[key] !== null) return null;
          const error = plan.invalid?.[key];
          return (
            <div key={key}>
              <label className="block text-sm font-medium" htmlFor={id + key}>
                {t[key]}
              </label>
              <input
                id={id + key}
                className="mt-1 min-h-11 w-full rounded-sm border border-line-strong bg-surface px-3 text-base tabular-nums"
                inputMode="numeric"
                autoComplete="off"
                value={input[key] ?? ''}
                onChange={(e) => setInput({ ...input, [key]: e.target.value })}
                aria-invalid={!!error}
                aria-describedby={error ? id + key + '-error' : undefined}
              />
              {error && (
                <p className="mt-1 text-sm text-accent" id={id + key + '-error'}>
                  {key === 'advanceMonths' ? t.monthsError : t.error}
                </p>
              )}
            </div>
          );
        })}
      </div>
      <div
        role="status"
        aria-atomic="true"
        className="space-y-2 border-t border-line pt-3 font-medium tabular-nums"
      >
        {!plan.invalid && (
          <>
            {(
              [
                [c.monthly, plan.monthly],
                [c.moveIn, plan.moveIn],
              ] as const
            ).map(([label, amount]) => (
              <p className="flex flex-wrap justify-between gap-2" key={label}>
                {label}
                <span>{total(amount, plan.monthlyIsPartial)}</span>
              </p>
            ))}
            {plan.difference !== null && (
              <p className="text-navy">{balance(plan.difference, plan.monthlyIsPartial)}</p>
            )}
          </>
        )}
      </div>
      <button
        type="button"
        className="my-1 min-h-11 text-sm text-navy underline underline-offset-4"
        onClick={() => setInput({})}
      >
        {t.reset}
      </button>
    </details>
  );
}
