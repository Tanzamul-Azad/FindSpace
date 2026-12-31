import { beforeAll, describe, expect, it } from 'vitest';
import type { AssistantReply, ListingCard } from '@findspace/contracts';
import { nextSteps } from './next-steps';
import { moveInLine, say } from './say';
import { loadText, type AssistantText } from './text';

const now = new Date('2026-12-25T12:00:00Z');
const nothing: AssistantReply = {
  topic: null,
  text: null,
  search: null,
  places: [],
  pages: [],
  go: null,
  offerAlert: false,
  guide: null,
};
const found = (params: string, total: number, unused: string[] = []): AssistantReply => ({
  ...nothing,
  search: { params, total, unused },
});
const place = {
  rent: 5500,
  serviceCharge: 500,
  utilitiesEstimate: 600,
  advanceMonths: 2,
  confirmedAt: '2026-12-25T06:00:00Z',
} as ListingCard;

let en: AssistantText;
let bn: AssistantText;
beforeAll(async () => {
  [en, bn] = await Promise.all([loadText.en(), loadText.bn()]);
});

describe('an answer in words', () => {
  it('says how many homes match, and for what', () => {
    const search = 'type=room&area=rampura&max=15000';
    expect(say(found(search, 3), 'en', en, now)).toBe(
      '3 homes match: Rooms in Rampura, up to ৳15,000 a month.',
    );
    expect(say(found(search, 0), 'en', en, now)).toContain('Nothing vacant matches this right now');
    expect(say(found(search, 3), 'bn', bn, now)).toContain('৩টা');
  });

  it('names a word or two it left out, but not a whole sentence', () => {
    expect(say(found('type=room', 3, ['pool']), 'en', en, now)).toContain('pool');
    expect(say(found('type=room', 3, ['my', 'cousin', 'says']), 'en', en, now)).not.toContain(
      'cousin',
    );
  });

  it('answers about the home itself from its own numbers', () => {
    const about = (topic: AssistantReply['topic'], home = place) =>
      say({ ...nothing, topic, places: [home] }, 'en', en, now);
    expect(about('advance')).toContain('৳17,600');
    expect(about('total')).toContain('৳6,600');
    expect(about('fresh')).toContain('6 hours ago');
    expect(about('advance', { ...place, advanceMonths: null })).toBe(en.a.here.advanceUnknown);
    expect(about('total', { ...place, serviceCharge: null })).toBe(
      en.a.here.totalPartial.replace('{amount}', '৳6,100'),
    );
  });

  it('distinguishes incomplete bills and an explicit zero advance', () => {
    const answer = (home: ListingCard) =>
      say({ ...nothing, topic: 'advance', places: [home] }, 'en', en, now);
    expect(answer({ ...place, serviceCharge: null })).toContain('at least');
    expect(answer({ ...place, advanceMonths: 0 })).toContain('No advance');
  });

  it('keeps the model’s own words, and admits what it did not understand', () => {
    expect(say({ ...nothing, text: 'Two rooms fit.' }, 'en', en, now)).toBe('Two rooms fit.');
    expect(say(nothing, 'bn', bn, now)).toBe(bn.a.topics.unclear);
  });
});

describe('guided follow-up questions', () => {
  it('shows exactly the references available in the previous answer', () => {
    const pick = { ...nothing, topic: 'choose_home' as const };
    expect(nextSteps(pick, en.a, 2, null)).toEqual(['The first one', 'The second one']);
    expect(nextSteps(pick, bn.a, 3, null)).toContain('তৃতীয়টা');
    expect(nextSteps(pick, en.a, 0, null)).not.toContain(en.a.next.first);
  });
  it('never offers a repeat question or points at a different open home', () => {
    const selection = {
      ...nothing,
      topic: 'advance' as const,
      places: [{ ...place, id: 'selected' }],
    };
    expect(nextSteps(selection, en.a, 1, null)).toEqual([
      en.a.next.monthly,
      en.a.hereExamples.fresh,
    ]);
    expect(nextSteps(selection, en.a, 1, 'other')).toEqual([]);
  });
});

it('compares only the supplied homes and keeps partial and missing costs explicit', () => {
  for (const [lang, dict] of [
    ['en', en],
    ['bn', bn],
  ] as const) {
    const results = {
      ...found('area=rampura', 2),
      places: [place, { ...place, advanceMonths: null }],
    };
    expect(nextSteps(results, dict.a, 2, null)[0]).toBe(dict.a.next.compare);
    const answer = { ...nothing, places: results.places, topic: 'compare' as const };
    expect(say(answer, lang, dict, now)).toBe(dict.a.here.compare);
    expect(nextSteps(answer, dict.a, 2, null)).toEqual([dict.a.next.first, dict.a.next.second]);
    expect(
      moveInLine({ ...place, advanceMonths: null }, lang, dict.a, dict.core.listing.from),
    ).toBe(dict.a.here.missingCost);
    expect(moveInLine(place, lang, dict.a, dict.core.listing.from)).toContain(
      lang === 'bn' ? '১৭,৬০০' : '17,600',
    );
    expect(
      moveInLine({ ...place, serviceCharge: null }, lang, dict.a, dict.core.listing.from),
    ).not.toEqual(moveInLine({ ...place, serviceCharge: 0 }, lang, dict.a, dict.core.listing.from));
  }
});
