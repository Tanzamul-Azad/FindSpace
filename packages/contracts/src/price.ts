/** What owners pay, in taka (ADR 0023). The texts in `packages/i18n` that name a price are tested against these. */
export const ownerPrices = {
  /** Posting, editing and confirming a standard listing. */
  place: 0,
  /** Owner Pro, for several places. Not on sale yet. */
  proMonth: 999,
} as const;
