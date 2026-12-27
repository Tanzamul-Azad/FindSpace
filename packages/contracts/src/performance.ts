import { z } from 'zod';

const count = z.number().int().nonnegative();
export const OwnerPerformance = z.array(
  z.object({
    listing: z.string(),
    views: count,
    inquiries: count,
    answered: count,
    minutes: count.nullable(),
    visits: count,
    attended: count,
    reveals: count,
  }),
);
export type OwnerPerformance = z.infer<typeof OwnerPerformance>;
