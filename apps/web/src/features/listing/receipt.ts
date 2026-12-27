import { costOf, type ListingCard } from '@findspace/contracts';
import { fill, formatNumber, formatTaka } from '@findspace/i18n/format';
import type { Locale } from '@findspace/i18n/locales';
import type { Dictionary } from '@/i18n/dictionary';
import { formatTotal } from './format-total';

type Charges = Pick<ListingCard, 'rent' | 'serviceCharge' | 'utilitiesEstimate' | 'advanceMonths'>;

/** Advance is based on rent alone. An unknown amount never implies a zero payment. */
export function receipt(charges: Charges, locale: Locale, t: Dictionary) {
  const { rent, serviceCharge, utilitiesEstimate, advanceMonths } = charges;
  const { cost: c, receipt: r } = t.detail;
  const cost = costOf(charges);
  const price = (value: number | null) => (value === null ? c.unknown : formatTaka(value, locale));
  const monthly = formatTotal(cost.monthly, cost.monthlyIsPartial, locale, t.listing.from);
  const advance = advanceMonths === null ? null : advanceMonths * rent;
  const monthlyLines = [
    [c.rent, price(rent)],
    [c.service, price(serviceCharge)],
    [c.utilities, price(utilitiesEstimate)],
  ] as const;
  const upfrontLines = [
    [r.first, monthly],
    [
      advanceMonths === null
        ? r.deposit
        : fill(r.formula, { n: formatNumber(advanceMonths, locale), rent: price(rent) }),
      price(advance),
    ],
  ] as const;
  const due =
    cost.moveIn === null
      ? c.unknown
      : formatTotal(cost.moveIn, cost.monthlyIsPartial, locale, t.listing.from);
  return {
    monthly,
    due,
    monthlyLines,
    upfrontLines,
    partial: cost.monthlyIsPartial,
    unknownAdvance: advance === null,
  };
}
