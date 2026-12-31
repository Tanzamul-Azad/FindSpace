import { describe, expect, it } from 'vitest';
import type { TravelMode } from '@findspace/contracts';
import { cashForStay, differences } from './compare-facts';

const place = (monthly: number, moveIn: number | null, minutes: number, partial = false) => ({
  cost: { monthly, moveIn, monthlyIsPartial: partial },
  listing: {
    commutes: [{ to: 'bracu' as const, minutes, mode: 'bus' as TravelMode }],
  },
});

describe('differences', () => {
  it('names the cheaper and the closer place', () => {
    expect(differences(place(5800, 11600, 30), place(6600, 11000, 12))).toEqual([
      { kind: 'monthly', better: 0, amount: 800 },
      { kind: 'moveIn', better: 1, amount: 600 },
      { kind: 'closer', better: 1, minutes: 18, to: 'bracu' },
    ]);
  });

  it('says nothing about money while a cost is unknown', () => {
    expect(differences(place(5800, 11600, 30), place(5000, 9000, 30, true))).toEqual([]);
  });

  it('leaves out an unknown advance and a trip a few minutes longer', () => {
    expect(differences(place(5800, null, 30), place(5800, 9000, 27))).toEqual([]);
  });
});

it('does not rank walking against bus travel to the same place', () => {
  const other = place(5000, 5000, 30);
  other.listing.commutes[0]!.mode = 'walk';
  expect(differences(place(5000, 5000, 12), other)).toEqual([]);
});

describe('cash needed over a stay', () => {
  it('counts the first month and advance once, without assuming a refund', () => {
    expect(cashForStay(place(5000, 15000, 0).cost, 3, 3)).toEqual({
      kind: 'estimate',
      amount: 25000,
    });
    expect(cashForStay(place(5000, 5000, 0).cost, null, 12)).toEqual({
      kind: 'estimate',
      amount: 60000,
    });
  });
  it('preserves lower bounds, missing advances and minimum stays', () => {
    expect(cashForStay(place(5000, 10000, 0, true).cost, null, 6)).toEqual({
      kind: 'from',
      amount: 35000,
    });
    expect(cashForStay(place(5000, null, 0).cost, null, 6)).toEqual({ kind: 'unknown' });
    expect(cashForStay(place(5000, 5000, 0).cost, 6, 3)).toEqual({ kind: 'minimum', minimum: 6 });
  });
});
