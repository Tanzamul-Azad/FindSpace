import { alternates } from '@/lib/site';
import type { Metadata } from 'next';
import { LegalPage } from '@/features/legal/legal-page';
import { getDictionary } from '@/i18n/dictionary';

export async function generateMetadata(): Promise<Metadata> {
  const { locale, t } = await getDictionary();
  return {
    title: t.privacy.metaTitle,
    description: t.privacy.metaDescription,
    alternates: alternates(locale, '/privacy'),
  };
}

export default async function Page() {
  const { locale, t } = await getDictionary();
  return <LegalPage text={t.privacy} locale={locale} />;
}
