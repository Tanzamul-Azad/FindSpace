import type { Message, Visit } from '@findspace/contracts';

/** A reply can arrive after its card has rolled off the latest page.
 * Preserve earlier scrollback, but never leave a cancelled visit actionable. */
export function mergeHistory(older: Message[], recent: Message[]) {
  const replies = new Map<number, Visit['state']>();
  let nextProposal = Infinity;
  for (const row of recent) {
    const v = row.visit;
    if (v?.replyTo) replies.set(v.replyTo, v.state);
    if (v && !v.answer) nextProposal = Math.min(nextProposal, Date.parse(row.at));
  }
  return older
    .map((row) => {
      const v = row.visit;
      if (!v || v.answer) return row;
      let state = replies.get(row.id) ?? v.state;
      if (
        Date.parse(v.at) > nextProposal &&
        Number.isFinite(nextProposal) &&
        ['asked', 'agreed', 'recheck', 'confirmed'].includes(state)
      )
        state = 'changed';
      return state === v.state ? row : { ...row, visit: { ...v, state } };
    })
    .concat(recent);
}
