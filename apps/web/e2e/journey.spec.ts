import { expect, test } from '@playwright/test';
import { expectNoAxeViolations } from './axe';

test.beforeEach(async ({ page }) => page.emulateMedia({ reducedMotion: 'reduce' }));

test('a printed board has a current status, safe share preview and itemized estimate', async ({
  page,
  request,
}) => {
  await page.goto('/en/listing/s-104?via=board&next=private');
  await expect(page.getByText('Latest update for this board')).toBeVisible();
  await expect(page.locator('meta[property="og:image"]')).toHaveAttribute(
    'content',
    /\/share\/en\/s-104\?v=\d+$/,
  );
  await page.getByRole('button', { name: 'Share this place' }).click();
  const dialog = page.getByRole('dialog');
  await expect(dialog.getByRole('textbox')).toHaveValue(/\/en\/listing\/s-104$/);
  await expect
    .poll(() => dialog.locator('img').evaluate((img: HTMLImageElement) => img.naturalWidth))
    .toBe(1200);
  await page.keyboard.press('Escape');
  const card = await request.get('/share/bn/s-104');
  expect(card.headers()['content-type']).toContain('image/png');
  expect((await card.body()).readUInt32BE(20)).toBe(630);
  expect((await request.get('/share/en/not-a-listing')).status()).toBe(404);
  await page.getByRole('link', { name: 'See or print the cost breakdown' }).click();
  await expect(page.getByRole('heading', { name: 'Move-in cost breakdown' })).toBeVisible();
  await expect(page.getByText(/from ৳6,500/).first()).toBeVisible();
  await expectNoAxeViolations(page);
});

test('offline reload shows just opted-in copies and always returns to live information', async ({
  page,
  context,
}) => {
  await page.goto('/en/listing/s-104');
  const keep = page.getByRole('button', { name: 'Keep offline' });
  await expect(keep).toBeEnabled({ timeout: 12000 });
  await page.waitForFunction(() => !!navigator.serviceWorker.controller);
  await keep.click();
  await expect(page.getByRole('button', { name: 'Remove offline copy' })).toBeVisible();
  const cached = await page.evaluate(async () => {
    const name = (await caches.keys()).find((key) => key.startsWith('findspace-offline-'));
    if (!name) return [];
    return (await (await caches.open(name)).keys()).map((r) => new URL(r.url).pathname).sort();
  });
  expect(cached).toEqual(['/icons/findspace.svg', '/offline.html']);
  try {
    await context.setOffline(true);
    await page.reload({ waitUntil: 'domcontentloaded' });
    await expect(page.getByRole('heading', { name: 'You’re offline' })).toBeVisible();
    await expect(page.locator('article')).toContainText('৳6,500');
    await page.getByRole('button', { name: 'Remove' }).click();
    await expect(page.locator('article')).toHaveCount(0);
  } finally {
    await context.setOffline(false);
  }
  await page.getByRole('button', { name: 'Try again' }).click();
  await expect(keep).toBeEnabled();
});
