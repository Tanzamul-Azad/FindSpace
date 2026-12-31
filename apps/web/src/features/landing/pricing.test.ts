import { expect, it } from 'vitest';
import { boostOffers, ownerPrices } from '@findspace/contracts';
import { fill, formatTaka } from '@findspace/i18n/format';
import { locales } from '@findspace/i18n/locales';

it.each(locales)('keeps standard listings free throughout the product (%s)', async (locale) => {
  const [site, assistant] = await Promise.all([
    import(`../../../../../packages/i18n/messages/site.${locale}.json`),
    import(`../../../../../packages/i18n/messages/assistant.${locale}.json`),
  ]);
  const { terms, help, list, workspace } = site.default;
  const text = JSON.stringify([terms, help, workspace.proBody, assistant.default.topics]);
  expect(ownerPrices.place).toBe(0);
  const month = formatTaka(ownerPrices.proMonth, locale);
  expect(JSON.stringify([site.default, assistant.default])).not.toMatch(/৳(299|২৯৯)/);
  for (const section of [terms, help, assistant.default.topics.fees, assistant.default.topics.post])
    expect(JSON.stringify(section)).toMatch(
      /always free|always use standard listings for free|সবসময় ফ্রি/,
    );
  expect(text).toContain(month);
  expect(list.intro.body).not.toMatch(/৳[\d০-৯]/);
  for (const [price] of text.matchAll(/৳[\d০-৯]+(?:,[\d০-৯]+)*/g)) expect([month]).toContain(price);
});

it.each(locales)(
  'separates optional, one-off Boost prices from the daily comparison (%s)',
  async (locale) => {
    const { landing } = (
      await import(`../../../../../packages/i18n/messages/landing.${locale}.json`)
    ).default;
    const copy = landing.pricing.boost;
    expect(copy.note).toMatch(/Proposed|প্রস্তাবিত/);
    expect(copy.body).toMatch(/stay free|সবসময় ফ্রি/);
    for (const { days, price, key } of boostOffers) {
      expect(copy[key]).toContain(new Intl.NumberFormat(locale).format(days));
      const amount = formatTaka(Math.round(price / days), locale);
      expect(fill(copy.daily, { price: amount })).toContain(amount);
    }
  },
);
