import { test, expect } from '@playwright/test';
import { signedInAsLister } from './accounts';

test('a lister can review the free portfolio and export it without joining Pro', async ({
  page,
}) => {
  await signedInAsLister(page);
  await page.goto('/en/host');
  const pro = page.locator('#pro');
  await expect(pro).toContainText('Free today');
  await pro.getByRole('button', { name: 'Open Insights' }).click();
  const report = page.getByRole('region', { name: 'Portfolio overview' });
  await expect(report).toBeVisible();
  const ready = page.waitForEvent('download');
  await report.getByRole('button', { name: 'Download CSV' }).click();
  const csv = await ready;
  expect(csv.suggestedFilename()).toBe('FindSpace-30d.csv');
  const stream = await csv.createReadStream();
  let content = '';
  for await (const chunk of stream) content += chunk.toString();
  expect(content).toContain('Listing status');
  expect(content).toContain('Last 30 days');
  expect(content).not.toContain('@');
});

test('video requires captions, permission and a compatible placement', async ({ page }) => {
  await page.goto('/en/advertise');
  const form = page.locator('form').filter({ has: page.locator('[name="organization"]') });
  await expect(form.locator('button[type=submit]')).toBeEnabled();
  const placement = form.locator('[name=placement]');
  const video = form.getByRole('radio', { name: 'Short video' });
  await placement.selectOption('local');
  await expect(video).toBeDisabled();
  await placement.selectOption('project');
  await video.check();
  await form
    .locator('input[type="file"]')
    .setInputFiles({ name: 'invalid.mp4', mimeType: 'video/mp4', buffer: Buffer.from('invalid') });
  await expect(form.getByRole('alert')).toContainText('cannot be previewed');
  await expect(form.locator('button[type=submit]')).toBeDisabled();
  await form.getByRole('button', { name: 'Remove file' }).click();
  for (const [name, value] of Object.entries({
    organization: 'Sample',
    name: 'Editorial',
    email: 'example@example.test',
    area: 'Rampura',
    headline: 'A neighbourhood project',
    description: 'People walking in the courtyard',
    seconds: '15',
    proposal: 'Overview of the available floor plans',
  }))
    await form.locator('[name="' + name + '"]').fill(value);
  await form.getByRole('checkbox').check();
  const sent = page.waitForRequest(
    (r) => r.url().endsWith('/v1/advertising-proposals') && r.method() === 'POST',
  );
  await form.locator('button[type=submit]').click();
  const payload = (await sent).postDataJSON();
  expect(payload.creative).toEqual({
    kind: 'video',
    headline: 'A neighbourhood project',
    description: 'People walking in the courtyard',
    seconds: 15,
    rights: true,
  });
  await expect(form).toHaveCount(0);
  await expect(page.getByText(/Proposal received · Q-/)).toBeVisible();
});

test('a search leads to a current comparison and a numbered follow-up', async ({
  page,
  isMobile,
}) => {
  await page.goto('/en/help');
  const trigger = isMobile
    ? page.getByRole('navigation', { name: 'Sections' }).getByRole('button', { name: /^Ask/ })
    : page.getByRole('button', { name: 'Ask FindSpace' });
  await trigger.click();
  const ask = page.getByRole('dialog', { name: 'Ask FindSpace' });
  const input = ask.getByRole('textbox');
  await input.fill('room in Rampura');
  await input.press('Enter');
  await ask.getByRole('button', { name: 'Compare these homes' }).click();
  await expect(ask.getByRole('log')).toContainText('Move-in includes');
  await expect(ask.getByText(/Move-in · |Move-in amount unknown/).first()).toBeVisible();
  await ask.getByRole('button', { name: 'The second one' }).click();
  await expect(ask.getByRole('log')).toContainText('The second one');
});
