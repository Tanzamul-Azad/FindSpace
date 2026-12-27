import { readFile } from 'node:fs/promises';
import { join } from 'node:path';
import { ImageResponse } from 'next/og';
import { costOf, placeName, type ListingDetail } from '@findspace/contracts';
import type { Locale } from '@findspace/i18n/locales';
import { dictionaryFor } from '@/i18n/dictionary';
import { qrMatrix, qrPath } from '@/lib/qr';
import { siteUrl } from '@/lib/site';
import { social } from './social-tokens';

// The built-in rasterizer has Latin glyphs. Keep native text in the localized
// title/description and point the QR back to the reader's original language.
export async function shareImage(listing: ListingDetail, locale: Locale) {
  const [t, logo] = await Promise.all([
    dictionaryFor('en'),
    readFile(join(process.cwd(), 'public/icons/findspace.svg'), 'base64'),
  ]);
  const cost = costOf(listing);
  const date = new Intl.DateTimeFormat('en-GB', {
    day: 'numeric',
    month: 'short',
    year: 'numeric',
    timeZone: 'Asia/Dhaka',
  }).format(new Date(listing.confirmedAt));
  const matrix = qrMatrix(
    siteUrl() + '/' + locale + '/listing/' + encodeURIComponent(listing.id) + '?via=board',
  );
  const side = matrix.length + 8;
  const size = side * Math.floor(320 / side);
  const title = t.listing.category[listing.category] + ' in ' + placeName(listing.block, 'en');
  const price = 'BDT ' + new Intl.NumberFormat('en-US').format(cost.monthly);
  return new ImageResponse(
    <div
      style={{
        display: 'flex',
        width: 1200,
        height: 630,
        background: social.surface,
        color: social.ink,
      }}
    >
      <div
        style={{
          display: 'flex',
          flexDirection: 'column',
          width: 758,
          padding: '60px 56px',
          justifyContent: 'space-between',
        }}
      >
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
          {/* eslint-disable-next-line @next/next/no-img-element -- next/og embeds the original SVG into the PNG */}
          <img src={'data:image/svg+xml;base64,' + logo} alt="FindSpace" width={248} height={66} />
          {listing.id.startsWith('s-') && (
            <span
              style={{
                fontSize: 23,
                background: social.sky,
                padding: '8px 16px',
                borderRadius: 50,
              }}
            >
              Sample listing
            </span>
          )}
        </div>
        <div style={{ display: 'flex', flexDirection: 'column' }}>
          <div style={{ fontSize: title.length > 31 ? 39 : 48, letterSpacing: -1 }}>{title}</div>
          <div style={{ fontSize: 28, color: social.muted, marginTop: 32 }}>
            {cost.monthlyIsPartial ? 'Monthly cost from' : 'Estimated monthly cost'}
          </div>
          <div
            style={{
              fontSize: price.length > 12 ? 72 : 88,
              fontWeight: 700,
              color: social.navy,
              letterSpacing: -3,
            }}
          >
            {price}
          </div>
        </div>
        <div
          style={{
            display: 'flex',
            fontSize: 25,
            color: social.muted,
            paddingTop: 24,
            borderTop: '2px solid ' + social.line,
          }}
        >
          Last confirmed · {date}
        </div>
      </div>
      <div
        style={{
          width: 442,
          display: 'flex',
          flexDirection: 'column',
          background: social.navy,
          color: social.surface,
          alignItems: 'center',
          justifyContent: 'center',
        }}
      >
        <div
          style={{
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            width: 336,
            height: 336,
            background: social.surface,
            borderRadius: 26,
          }}
        >
          <svg width={size} height={size} viewBox={'-4 -4 ' + side + ' ' + side}>
            <path fill={social.ink} d={qrPath(matrix)} />
          </svg>
        </div>
        <span style={{ marginTop: 34, fontSize: 30 }}>Scan to check availability</span>
      </div>
    </div>,
    {
      width: 1200,
      height: 630,
      headers: {
        'Cache-Control': 'public, max-age=30, must-revalidate',
        'X-Robots-Tag': 'noindex',
      },
    },
  );
}
