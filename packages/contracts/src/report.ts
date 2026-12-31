import { z } from 'zod';

/** What something written to the team from the help page is about. */
export const QuestionTopic = z.enum(['account', 'privacy', 'listing', 'other']);
export type QuestionTopic = z.infer<typeof QuestionTopic>;

export const adFormats = ['text', 'image', 'video'] as const;
export const AdCreative = z.object({
  kind: z.enum(adFormats),
  headline: z.string().max(80),
  description: z.string().max(400),
  seconds: z.number().int().min(6).max(30).optional(),
  rights: z.boolean(),
});
export type AdCreative = z.infer<typeof AdCreative>;

export interface AdvertisingProposal {
  creative?: AdCreative;
  organization: string;
  name: string;
  email: string;
  area: string;
  budget: string;
  placement: string;
  duration: string;
  proposal: string;
}
