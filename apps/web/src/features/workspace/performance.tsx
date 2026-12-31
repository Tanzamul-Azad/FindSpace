'use client';
import { useEffect, useState } from 'react';
import { OwnerPerformance } from '@findspace/contracts';
import { Button } from '@findspace/ui/button';
import { Skeleton } from '@findspace/ui/skeleton';
import { api } from '@/lib/api';
import { portfolio, type Source } from './portfolio';
import { PortfolioReport, type ReportProps } from './portfolio-report';

export function Performance({
  items,
  now,
  ...props
}: ReportProps & { items: Source[]; now: number }) {
  const t = props.workspace.performance;
  const [data, setData] = useState<OwnerPerformance | null>();
  const [attempt, setAttempt] = useState(0);
  useEffect(() => {
    const controller = new AbortController();
    void api('/v1/me/performance', {
      schema: OwnerPerformance,
      fresh: true,
      signal: controller.signal,
    }).then(
      (metrics) => {
        if (!controller.signal.aborted) setData(metrics);
      },
      () => {
        if (!controller.signal.aborted) setData(null);
      },
    );
    return () => controller.abort();
  }, [attempt]);
  if (data === null)
    return (
      <div>
        <p role="alert" className="mb-4">
          {t.error}
        </p>
        <Button
          onClick={() => {
            setData(undefined);
            setAttempt((a) => a + 1);
          }}
        >
          {t.retry}
        </Button>
      </div>
    );
  if (!data) return <Skeleton className="h-56 w-full" />;

  return <PortfolioReport {...props} entries={portfolio(items, data, now)} />;
}
