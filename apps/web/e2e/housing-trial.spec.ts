import { expect, test } from '@playwright/test';
import { signedIn } from './accounts';
import { expectNoAxeViolations } from './axe';

test('housing requests require explicit consent, survive a language change and can be withdrawn', async ({
  page,
}) => {
  await page.emulateMedia({ reducedMotion: 'reduce' });
  await signedIn(page);
  await page.goto('/en/me');
  const region = page.locator('#housing-request');
  await expect(page.locator('#alerts')).toBeVisible();
  if (process.env.HOUSING_NEEDS_PREVIEW !== 'true') {
    await expect(region).toHaveCount(0);
    expect((await page.request.get('/api/v1/me/housing-need')).status()).toBe(404);
    return;
  }
  await expect(region).toBeVisible();
  await region.locator('[name="area"]').selectOption('rampura');
  await region.locator('[name="maxMonthly"]').fill('20000');
  const move = region.locator('[name="moveBy"]');
  await move.fill((await move.getAttribute('max'))!);
  await region.getByRole('button', { name: 'Save request' }).click();
  await expect(region.getByRole('alert')).toBeVisible();
  await region.locator('[name="roommates"]').check();
  await region.locator('[name="category"]').selectOption('flat');
  await expect(region.locator('[name="roommates"]')).toHaveCount(0);
  await region.locator('[name="owners"]').check();
  await region.getByRole('button', { name: 'Save request' }).click();
  await expect(region.getByText(/Active until/)).toBeVisible();
  await page.goto('/bn/me');
  await expect(region.locator('[name="maxMonthly"]')).toHaveValue('20000');
  await region.locator('[name="category"]').selectOption('seat');
  await region.locator('[name="roommates"]').check();
  await region.getByRole('button', { name: 'অনুরোধ বদলান' }).click();
  await expect(region.getByText(/রুমমেট গ্রুপ/)).toBeVisible();
  await expectNoAxeViolations(page);
  await region.getByRole('button', { name: 'অনুরোধ তুলে নিন' }).click();
  await expect(region.getByRole('button', { name: 'অনুরোধ রাখুন' })).toBeVisible();
  expect((await (await page.request.get('/api/v1/me/housing-need')).json()).need).toBeNull();
});
test('unconfigured preview does not claim installed native applications', async ({ request }) => {
  for (const path of ['assetlinks.json', 'apple-app-site-association']) {
    const response = await request.get('/.well-known/' + path, { maxRedirects: 0 });
    expect(response.status()).toBe(404);
    expect(response.headers()['cache-control']).toContain('no-store');
  }
  const manifest = await (await request.get('/manifest.webmanifest')).json();
  expect(manifest.id).toBe('/en');
  expect(manifest.shortcuts.map((item: { url: string }) => item.url)).toEqual([
    '/en/search',
    '/bn/search',
  ]);
});
