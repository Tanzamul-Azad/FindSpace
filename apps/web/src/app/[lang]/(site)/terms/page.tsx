import { alternates } from '@/lib/site';
import type { Metadata } from 'next';
import { LegalPage } from '@/features/legal/legal-page';
import { getDictionary } from '@/i18n/dictionary';

export async function generateMetadata(): Promise<Metadata> {
  const { locale, t } = await getDictionary();
  return {
    title: t.terms.metaTitle,
    description: t.terms.metaDescription,
    alternates: alternates(locale, '/terms'),
  };
}

export default async function Page() {
  const { locale, t } = await getDictionary();
  return <LegalPage text={t.terms} locale={locale} />;
}
