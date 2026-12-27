import { PageMain } from '@/components/page-main';
import { Activity } from '@/features/account/activity';
import { getDictionary } from '@/i18n/dictionary';

export async function generateMetadata() {
  const { t } = await getDictionary();
  return { title: t.nav.account.notifications, robots: { index: false, follow: false } };
}
export default async function Page() {
  const { locale, t } = await getDictionary();
  return (
    <PageMain>
      <section className="mx-auto max-w-3xl py-8 md:py-12">
        <h1 className="text-3xl tracking-tight md:text-4xl">{t.nav.account.notifications}</h1>
        <p className="mt-3 mb-6 text-muted">{t.activity.description}</p>
        <Activity locale={locale} t={t.activity} signin={t.nav.signin} />
      </section>
    </PageMain>
  );
}
