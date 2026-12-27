import { isLocale } from '@findspace/i18n/locales';
import { findListing } from '@/features/listing/data';
import { shareImage } from '@/features/listing/share-image';

export async function GET(_request: Request, { params }: RouteContext<'/share/[lang]/[id]'>) {
  const { lang, id } = await params;
  if (isLocale(lang) && /^[a-zA-Z0-9_-]{1,48}$/.test(id)) {
    const listing = await findListing(id);
    if (listing) return shareImage(listing, lang);
  }
  return new Response(null, { status: 404, headers: { 'Cache-Control': 'no-store' } });
}
