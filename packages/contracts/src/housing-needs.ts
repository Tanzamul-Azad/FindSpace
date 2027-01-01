import { z } from 'zod';
import { AreaId } from './areas';
import { Category } from './listing';

// Private local preview. Neither side ever receives a list of people or an exact count.
const InterestBand = z.enum(['3+', '10+']).nullable();
const preferences = {
  area: AreaId,
  category: Category,
  maxMonthly: z.int().min(1).max(1_000_000),
  moveBy: z.iso.date(),
  owners: z.boolean(),
  roommates: z.boolean(),
};

function hasConsent(value: { owners: boolean; roommates: boolean; category: Category }) {
  return (value.owners || value.roommates) && !(value.roommates && value.category === 'flat');
}

export const HousingNeedInput = z
  .strictObject({ ...preferences, expectedVersion: z.int().nonnegative() })
  .refine(hasConsent);
export type HousingNeedInput = z.infer<typeof HousingNeedInput>;

export const HousingNeedWithdrawal = z.strictObject({ expectedVersion: z.int().positive() });
export type HousingNeedWithdrawal = z.infer<typeof HousingNeedWithdrawal>;

const HousingNeed = z
  .strictObject({
    ...preferences,
    version: z.int().positive(),
    expiresAt: z.iso.datetime({ offset: true }),
  })
  .refine(hasConsent);

export const HousingNeedAnswer = z.strictObject({
  need: HousingNeed.nullable(),
  roommateBand: InterestBand,
  places: z.array(z.string().min(1)).max(6),
});
export type HousingNeedAnswer = z.infer<typeof HousingNeedAnswer>;

export const HousingDemand = z.strictObject({ band: InterestBand });
export type HousingDemand = z.infer<typeof HousingDemand>;

export const HousingPortfolio = z.strictObject({
  listed: z.int().nonnegative(),
  visible: z.int().nonnegative(),
  visits: z
    .array(
      z.strictObject({
        listing: z.string().min(1),
        at: z.iso.datetime({ offset: true }),
        bookings: z.int().positive(),
        conflict: z.boolean(),
      }),
    )
    .max(50),
  reviewable: z.array(z.string().min(1)).max(20),
});
export type HousingPortfolio = z.infer<typeof HousingPortfolio>;
