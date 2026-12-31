import { z } from 'zod';
import { ListingCard } from './listing';

export const boostOffers = [
  { key: 'short', days: 3, price: 200 },
  { key: 'week', days: 7, price: 300 },
] as const;

const plan = z.object({
  days: z.union([z.literal(3), z.literal(7)]),
  amount: z.number().int().positive(),
});
export const Boost = z.object({
  eligible: z.boolean(),
  selling: z.boolean(),
  version: z.string(),
  plans: z.array(plan),
  renewals: z.array(
    z.object({
      days: plan.shape.days,
      checks: z.array(z.enum(['vacancy', 'evidence'])),
    }),
  ),
  order: plan
    .extend({
      reference: z.string().uuid(),
      state: z.enum(['due', 'pending', 'paid', 'failed', 'refunded', 'expired']),
      endsAt: z.string().nullable(),
      receipt: z.string().nullable(),
    })
    .nullable(),
});
export type Boost = z.infer<typeof Boost>;
export const SponsoredMatches = z
  .array(z.object({ listing: ListingCard, endsAt: z.string() }))
  .max(4);

/** What owners pay, in taka (ADR 0023). The texts in `packages/i18n` that name a price are tested against these. */
export const ownerPrices = {
  /** Posting, editing and confirming a standard listing. */
  place: 0,
  /** Owner Pro, for several places. Not on sale yet. */
  proMonth: 999,
} as const;

export const ProInterest = z.object({ interested: z.boolean() });
