import { expect, test } from '@playwright/test';

test('older conversations load on demand, recover from an outage and retain keyboard focus', async ({
  page,
}) => {
  const user = {
    id: 'reader',
    firstName: 'Reader',
    email: null,
    phoneMasked: null,
    intent: 'find',
    profileComplete: true,
    search: '',
    staff: [],
  };
  const rows = Array.from({ length: 51 }, (_, i) => ({
    id: 'c-' + i,
    role: 'renter',
    whatsapp: false,
    unread: 0,
    blocked: null,
    last: null,
    place: { id: 's-101', category: 'seat', block: null, photoUrl: null, shown: true },
    with: { firstName: { en: 'Owner ' + i, bn: 'মালিক' }, avatarPath: null, sinceYear: 2024 },
  }));
  await page.route('**/api/v1/auth/session', (r) => r.fulfill({ json: { user } }));
  let attempts = 0;
  await page.route(/\/api\/v1\/me\/messages(\?.*)?$/, (r) => {
    const after = new URL(r.request().url()).searchParams.get('after');
    if (!after)
      return r.fulfill({ json: { conversations: rows.slice(0, 50), nextCursor: 'older:50' } });
    expect(after).toBe('older:50');
    if (++attempts === 1) return r.fulfill({ status: 503, json: { code: 'UNAVAILABLE' } });
    return r.fulfill({ json: { conversations: rows.slice(49), nextCursor: null } });
  });
  await page.goto('/en/messages');
  const links = page.locator('nav a[href^="/en/messages/c-"]');
  await expect(links).toHaveCount(50);
  expect(attempts).toBe(0);
  const more = page.getByRole('button', { name: 'Load older conversations' });
  await more.click();
  const retry = page.getByRole('button', { name: 'Try again' });
  await expect(retry).toBeVisible();
  await expect(links).toHaveCount(50);
  await retry.click();
  await expect(links).toHaveCount(51);
  await expect(links.last()).toBeFocused();
  await expect(more).toHaveCount(0);
  expect(attempts).toBe(2);
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
});
