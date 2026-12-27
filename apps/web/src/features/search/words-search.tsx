'use client';
import { useId, useEffect, useRef, useState } from 'react';
import { useRouter, useSearchParams } from 'next/navigation';
import { useHydrated } from '@/lib/use-hydrated';
import { api, newIdempotencyKey } from '@/lib/api';
import { Search } from 'lucide-react';
import { fill } from '@findspace/i18n/format';
import type { Locale } from '@findspace/i18n/locales';
import { buttonStyles } from '@findspace/ui/button';
import { cn } from '@findspace/ui/cn';
import type { Dictionary } from '@/i18n/dictionary';

interface WordsSearchProps {
  locale: Locale;
  filters: string;
  t: Dictionary['search']['words'];
}

/**
 * A search in the person's own words, Bangla, English or Banglish. It turns into the ordinary
 * filters under it, and says which words had no filter.
 */
export function WordsSearch({ locale, filters, t }: WordsSearchProps) {
  const hydrated = useHydrated();
  const router = useRouter();
  const here = useSearchParams().toString();
  const [result, setResult] = useState<{ query: string; unused: string; words: string } | null>(
    null,
  );
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string>();
  const errorId = useId();
  const pending = useRef(false);
  useEffect(() => {
    if (!filters) return;
    let sent = false;
    const key = newIdempotencyKey();
    const record = () => {
      if (sent || document.visibilityState !== 'visible' || !navigator.onLine) return;
      sent = true;
      void api('/v1/search-impressions', {
        method: 'POST',
        body: { filters },
        idempotencyKey: key,
        schema: { safeParse: () => ({ success: true, data: null }) },
      }).catch(() => {
        sent = false;
      });
    };
    record();
    window.addEventListener('online', record);
    document.addEventListener('visibilitychange', record);
    return () => {
      window.removeEventListener('online', record);
      document.removeEventListener('visibilitychange', record);
    };
  }, [filters]);
  const match = result?.query === here ? result : null;
  const unused = match?.unused;
  async function submit(form: FormData) {
    const words = String(form.get('q') ?? '').trim();
    if (pending.current) return;
    if (!words) {
      setError(t.required);
      return;
    }
    pending.current = true;
    setBusy(true);
    setError(undefined);
    try {
      // Parsing a typed request is optional. Keep its validation library out of the result list.
      const { DescribedSearch } = await import('@findspace/contracts');
      const found = await api('/v1/describe-search', {
        method: 'POST',
        body: { q: words },
        schema: DescribedSearch,
      });
      const query = new URLSearchParams(found.params).toString();
      setResult({ query, unused: found.unused.join(', '), words });
      router.push('/' + locale + '/search' + (query ? '?' + query : ''));
    } catch {
      setError(navigator.onLine ? t.failed : t.offline);
      setResult({ query: here, unused: '', words });
    } finally {
      pending.current = false;
      setBusy(false);
    }
  }
  return (
    <div className="mb-3 min-[1700px]:mb-0 min-[1700px]:min-w-0 min-[1700px]:flex-1">
      <form
        // A new search starts from its own words, not from what was typed before it.
        key={here}
        onSubmit={(event) => {
          event.preventDefault();
          void submit(new FormData(event.currentTarget));
        }}
        aria-busy={busy}
        role="search"
        className="flex h-14 items-center gap-2 rounded-full border border-line-strong bg-surface pr-1.5 pl-5 shadow-rest focus-within:outline-2 focus-within:outline-offset-2 focus-within:outline-navy"
      >
        <Search aria-hidden="true" className="size-5 shrink-0 text-muted" strokeWidth={1.75} />
        <input
          name="q"
          type="search"
          required
          readOnly={busy}
          onChange={() => error && setError(undefined)}
          aria-invalid={error === t.required}
          aria-describedby={error ? errorId : undefined}
          maxLength={200}
          autoComplete="off"
          enterKeyHint="search"
          defaultValue={match?.words ?? ''}
          aria-label={t.label}
          placeholder={t.example}
          className="h-full min-w-0 flex-1 bg-transparent text-base text-ellipsis outline-none placeholder:text-muted [&::-webkit-search-cancel-button]:hidden"
        />
        <button
          disabled={!hydrated || busy}
          type="submit"
          className={cn(buttonStyles({ size: 'md' }), 'rounded-full')}
        >
          {error && error !== t.required ? t.retry : t.submit}
        </button>
      </form>
      {error && (
        <p role="alert" id={errorId} className="mt-2 px-5 text-sm text-accent">
          {error}
        </p>
      )}
      {unused && (
        <p role="status" className="mt-2 px-5 text-[15px] text-ink/75">
          {fill(match?.query ? t.unused : t.nothing, { words: unused })}
        </p>
      )}
    </div>
  );
}
