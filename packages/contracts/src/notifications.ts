import { z } from 'zod';
export const noticeKinds = ['message', 'visit', 'match', 'review', 'availability'] as const;
export const NoticeFeed = z.object({
  items: z.array(
    z.object({
      id: z.number().int().positive(),
      kind: z.enum(noticeKinds),
      ref: z.string().regex(/^[A-Za-z0-9_-]+$/),
      at: z.string().datetime({ offset: true }),
      read: z.boolean(),
    }),
  ),
  muted: z.array(z.enum(noticeKinds)).default([]),
  next: z.number().int().positive().nullable(),
});
export type NoticeFeed = z.infer<typeof NoticeFeed>;
