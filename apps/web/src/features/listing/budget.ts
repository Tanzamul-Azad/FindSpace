import { costOf } from '@findspace/contracts/cost';
import { toLatinDigits } from '@findspace/i18n/format';

export type Charges = Parameters<typeof costOf>[0];
export type Estimates = Partial<Record<Exclude<keyof Charges, 'rent'> | 'budget', string>>;

function amount(text = '', months = false) {
  const value = toLatinDigits(text.trim());
  if (!value) return null;
  // Accept plain digits, lakh grouping, or international thousands. Never strip a decimal or a sign.
  if (!/^(?:\d+|\d{1,2}(?:,\d{2})*,\d{3}|\d{1,3}(?:,\d{3})+)$/.test(value)) return 'invalid';
  const n = Number(value.replaceAll(',', ''));
  return n <= (months ? 99 : 999999999) ? n : 'invalid';
}

export function estimate(charges: Charges, input: Estimates) {
  const budget = amount(input.budget);
  const serviceCharge = charges.serviceCharge ?? amount(input.serviceCharge);
  const utilitiesEstimate = charges.utilitiesEstimate ?? amount(input.utilitiesEstimate);
  const advanceMonths = charges.advanceMonths ?? amount(input.advanceMonths, true);
  if (
    budget === 'invalid' ||
    serviceCharge === 'invalid' ||
    utilitiesEstimate === 'invalid' ||
    advanceMonths === 'invalid'
  ) {
    return {
      invalid: {
        budget: budget === 'invalid',
        serviceCharge: serviceCharge === 'invalid',
        utilitiesEstimate: utilitiesEstimate === 'invalid',
        advanceMonths: advanceMonths === 'invalid',
      },
    } as const;
  }
  const cost = costOf({ rent: charges.rent, serviceCharge, utilitiesEstimate, advanceMonths });
  return {
    ...cost,
    difference: budget === null ? null : budget - cost.monthly,
    invalid: null,
  } as const;
}
