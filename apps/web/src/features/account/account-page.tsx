import { connection } from 'next/server';
import HousingTrial from './housing-trial';
import { Suspense } from 'react';
import { PageMain } from '@/components/page-main';
import { getDictionary } from '@/i18n/dictionary';
import { AccountSkeleton, AccountWorkspace } from './account-workspace';

async function LocalTrial() {
  await connection();
  if (process.env.HOUSING_NEEDS_PREVIEW !== 'true' || process.env.SITE_STAGE === 'live')
    return null;
  const { locale, t } = await getDictionary();
  const { loading, failed, retry, conflict, saved, notSaved } = t.account;
  return (
    <HousingTrial
      locale={locale}
      t={t.housingTrial}
      types={t.search.type}
      common={{ loading, failed, retry, conflict, saved, notSaved }}
    />
  );
}

export async function AccountPage() {
  const { locale, t } = await getDictionary();
  const { account, auth, listing, search, nav } = t;
  return (
    <PageMain>
      <Suspense fallback={<AccountSkeleton label={account.loading} />}>
        <AccountWorkspace
          preview={
            <Suspense fallback={null}>
              <LocalTrial />
            </Suspense>
          }
          locale={locale}
          text={{
            account,
            about: auth.about,
            looking: auth.looking,
            common: auth.common,
            types: search.type,
            sentence: {
              search: {
                alert: search.alert,
                near: search.near,
              },
              listing: { features: listing.features, places: listing.places },
            },
            links: {
              saved: t.saved.title,
              messages: nav.account.messages,
              notifications: nav.account.notifications,
              host: nav.account.host,
              finish: nav.account.finish,
              signOut: nav.account.signOut,
              signedOut: nav.account.signedOut,
              signOutFailed: nav.account.signOutFailed,
              signIn: nav.signin,
              privacy: t.privacy.title,
            },
          }}
        />
      </Suspense>
    </PageMain>
  );
}
