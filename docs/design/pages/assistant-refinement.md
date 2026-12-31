# Following a rental search in Ask FindSpace

Extend the existing [panel](assistant.md). Renters comparing a handful of homes need to keep their search and ask a specific question without retyping. Owners need to distinguish free listing, optional exposure, interest in Pro and business proposals.

1. Keep the question, answer, cards, optional action and suggested follow-ups in that reading order.
2. Make the cost difference easy to inspect. Show the known monthly and move-in amounts together for each home, without a winner, ranking or inferred missing bills.
3. Use the current white panel, navy actions, sky suggestions and tabular figures. Avoid additional modal layers or icons.
4. Reuse the result row, link, save action and cost calculation. Load no new artwork or libraries. On a narrow phone stack costs and allow follow-ups to wrap.
5. Preserve the existing progress, offline, error and retry paths. Explain when a home is no longer shown. Never substitute a home for one the renter chose.

## Interaction decisions

- **What can I ask next?** Follow the existing [suggestion pattern](https://www.nngroup.com/articles/prompt-suggestions/) and [assistant layout references](assistant.md). Show up to two relevant actions, or one choice per visible home when resolving a reference. Use ordinary bilingual prompts the rules can answer. Never set an alert, buy a plan or accept a quote automatically.
- **Which home do I mean?** Reuse the order of the most recent result. A clarification must carry the question into the next turn. Recheck availability before answering.
- **What would I pay?** Keep the [saved comparison](saved.md) distinction between monthly bills and move-in cash. In a narrow panel, retain the same reading order in each row instead of horizontally scrolling a table. Paid placement cannot affect this list.
- **Which owner action is right?** Distinguish a normal listing, a proposed Boost, Pro interest and business advertising. Keep factual answers local even with an external preview service selected.

Review in both languages at 390, 768, 1024 and 1440 px. Include a repeated question, a removed or expired home, a missing advance, a reset and keyboard selection. Browser checks supplement, and cannot replace, physical-device review.
