'use client';

import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { lazy, Suspense } from 'react';
import { buttonStyles } from '@findspace/ui/button';
import { PersonHero } from '@/components/person-hero';
import { useSession } from '@/features/auth/session';
import student from '@/images/scenes/student.webp';
import { InboxSkeleton } from './inbox-skeleton';
import type { MessagesProps } from './messages-page';

const InboxView = lazy(() => import('./inbox-view'));

export function Messages(data: MessagesProps) {
  const { locale, t } = data;
  const here = usePathname();
  const user = useSession();
  const waiting = <InboxSkeleton label={t.loading} />;
  if (user === undefined) return waiting;
  if (!user) {
    return (
      <PersonHero title={t.signInTitle} lead={t.signInLede} scene={student}>
        <Link
          className={buttonStyles({ variant: 'on-dark' })}
          href={`/${locale}/signin?next=${encodeURIComponent(here)}`}
        >
          {t.signIn}
        </Link>
      </PersonHero>
    );
  }
  return (
    <Suspense fallback={waiting}>
      <InboxView key={user.id} userId={user.id} data={data} />
    </Suspense>
  );
}
