'use client';

import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { lazy, Suspense } from 'react';
import { buttonStyles } from '@findspace/ui/button';
import { useSession } from '@/features/auth/session';
import { Gate } from './gate';
import type { WorkspaceProps } from './workspace-page';

const OwnerContent = lazy(() => import('./owner-content'));

/** Keep listing, conversation and editing tools off the public sign-in screen. */
export function OwnerData(props: WorkspaceProps & { resume: string }) {
  const user = useSession();
  const here = usePathname();
  const { t, locale, header } = props;
  const waiting = <Gate header={header} loading={t.loading} title={t.signInTitle} action={null} />;
  if (user === undefined) return waiting;
  if (user) {
    return (
      <Suspense fallback={waiting}>
        <OwnerContent key={user.id} {...props} owner={user.id} />
      </Suspense>
    );
  }
  return (
    <Gate
      header={header}
      loading={null}
      title={t.signInTitle}
      lede={t.signInLede}
      action={
        <Link
          className={buttonStyles()}
          href={`/${locale}/signin?next=${encodeURIComponent(here)}`}
        >
          {t.signIn}
        </Link>
      }
    />
  );
}
