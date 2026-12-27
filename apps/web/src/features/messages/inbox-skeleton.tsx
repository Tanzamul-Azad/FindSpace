import { Skeleton } from '@findspace/ui/skeleton';

export function InboxSkeleton({ label }: { label: string }) {
  return (
    <div role="status" className="grid gap-4 py-8 lg:grid-cols-[22rem_1fr]">
      <span className="sr-only">{label}</span>
      <Skeleton className="h-[60dvh] rounded-lg" />
      <Skeleton className="h-[60dvh] rounded-lg max-lg:hidden" />
    </div>
  );
}
