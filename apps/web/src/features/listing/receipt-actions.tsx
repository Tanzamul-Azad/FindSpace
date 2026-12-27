'use client';

import { useState } from 'react';
import { Copy, Printer } from 'lucide-react';
import { Button } from '@findspace/ui/button';
import type { Dictionary } from '@/i18n/dictionary';

export function ReceiptActions({ text, t }: { text: string; t: Dictionary['detail']['receipt'] }) {
  const [result, setResult] = useState<'copied' | 'manual'>();
  return (
    <div className="mt-5 print:hidden">
      <div className="flex flex-wrap gap-3">
        <Button onClick={() => window.print()}>
          <Printer aria-hidden="true" />
          {t.print}
        </Button>
        <Button
          variant="secondary"
          onClick={async () => {
            try {
              await navigator.clipboard.writeText(text);
              setResult('copied');
            } catch {
              setResult('manual');
            }
          }}
        >
          <Copy aria-hidden="true" />
          {t.copy}
        </Button>
      </div>
      <p role="status" className="mt-2 text-sm">
        {result === 'copied' ? t.copied : null}
      </p>
      {result === 'manual' && (
        <textarea
          readOnly
          rows={8}
          aria-label={t.copy}
          className="w-full rounded-sm border border-line-strong p-3"
          value={text}
          onFocus={(e) => e.currentTarget.select()}
        />
      )}
    </div>
  );
}
