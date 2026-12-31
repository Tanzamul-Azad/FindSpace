import { expect, test } from '@playwright/test';
import { signedIn, signedInAsLister } from './accounts';

test('Pro interest belongs to the account, survives reload and can be removed', async ({
  page,
}) => {
  await signedIn(page);
  await page.goto('/en/host');
  const pro = page.locator('#pro');
  const join = pro.getByRole('button', { name: 'Register interest' });
  const leave = pro.getByRole('button', { name: 'Withdraw interest' });
  await expect(join).toBeEnabled();
  await join.click();
  await expect(leave).toBeEnabled();
  await page.reload();
  await leave.click();
  await expect(join).toBeEnabled();
  await expect(pro).toContainText('does not start a subscription');
});

test('a live home shows Boost terms without offering checkout in preview', async ({ page }) => {
  await signedInAsLister(page);
  await page.goto('/en/host');
  const card = page
    .locator('article')
    .filter({ has: page.getByRole('button', { name: 'Still vacant' }) })
    .first();
  const boost = card.locator('details').filter({ hasText: 'Boost this listing' });
  await boost.locator(':scope > summary').click();
  await boost.getByText('Where will it appear?').click();
  await expect(boost.getByText(/At most three appearances/)).toBeVisible();
  await expect(boost).toContainText('without paying');
  await expect(boost.getByRole('button', { name: /3 days/ })).toBeVisible();
  await expect(boost.getByRole('button', { name: /7 days/ })).toBeVisible();
  await expect(boost.getByRole('button', { name: /Continue to payment/ })).toHaveCount(0);
});

test('a proposal records the requested window and shows a reference, not a sale', async ({
  page,
}) => {
  await page.goto('/en/advertise');
  const form = page.locator('form').filter({ has: page.locator('[name="organization"]') });
  await expect(form.locator('button[type=submit]')).toBeEnabled();
  for (const [name, value] of Object.entries({
    organization: 'Sample',
    name: 'Example',
    email: 'demo@example.test',
    area: 'Rampura',
    proposal: 'Area guide for new residents',
  })) {
    await form.locator('[name="' + name + '"]').fill(value);
  }
  await form.locator('[name=duration]').selectOption('14');
  await form.locator('[name=placement]').selectOption('local');
  const request = page.waitForRequest(
    (req) => req.url().endsWith('/v1/advertising-proposals') && req.method() === 'POST',
  );
  await form.locator('button[type=submit]').click();
  expect((await request).postDataJSON()).toMatchObject({ placement: 'local', duration: '14' });
  await expect(page.getByText(/Proposal received · Q-/)).toBeVisible();
});
