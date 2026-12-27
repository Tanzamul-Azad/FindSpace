import { act, renderHook } from '@testing-library/react';
import { afterEach, expect, test, vi } from 'vitest';
import type { ListerPlace } from '@findspace/contracts';
import { clearLocalDrafts, editPlace, emptyDraft, finishDraft, saveDraft, useDraft } from './draft';

const accountPlace: ListerPlace = {
  ...emptyDraft,
  version: 1,
  review: 'draft',
  availability: 'available',
  confirmedAt: null,
  availableFrom: null,
  gateClosesAt: null,
  authority: 'owner',
  photos: [],
  checks: [],
  sentBack: null,
  missing: [],
  id: 'test-place',
  contact: { hours: '', reveal: false, whatsapp: false },
  options: [],
  features: [],
  rent: 9000,
};

afterEach(() => {
  vi.restoreAllMocks();
  clearLocalDrafts();
});

test('editing another place keeps the unsent draft even if storage is full', () => {
  vi.spyOn(Storage.prototype, 'setItem').mockImplementation(() => {
    throw new DOMException('Storage full', 'QuotaExceededError');
  });
  const { result, unmount } = renderHook(useDraft);
  act(() => saveDraft({ rent: 5200, resume: 'cost', features: ['lift'] }));
  act(() => editPlace(accountPlace));
  expect(result.current.placeId).toBe('test-place');
  act(() => finishDraft());
  expect(result.current).toMatchObject({
    rent: 5200,
    resume: 'cost',
    features: ['lift'],
    placeId: null,
  });
  unmount();
});

test('a sign-out clears both the active draft and the parked one', () => {
  const { result, unmount } = renderHook(useDraft);
  act(() => saveDraft({ rent: 4000 }));
  act(() => editPlace(accountPlace));
  act(() => clearLocalDrafts());
  act(() => editPlace(accountPlace));
  act(() => finishDraft());
  expect(result.current.rent).toBeNull();
  unmount();
});
