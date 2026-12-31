import { readFile } from 'node:fs/promises';
import { expect, test } from '@playwright/test';
import { signedIn, signedInAsLister, call } from './accounts';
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
  const image = dialog.getByRole('link', { name: 'Download card (PNG)' });
  await expect(image).toHaveAttribute('href', '/share/en/s-104');
  const download = page.waitForEvent('download');
  await image.click();
  const file = await download;
  expect(file.suggestedFilename()).toBe('FindSpace-listing.png');
  expect(await file.failure()).toBeNull();
  const png = await readFile(await file.path());
  expect(png.subarray(1, 4).toString()).toBe('PNG');
  expect([png.readUInt32BE(16), png.readUInt32BE(20)]).toEqual([1200, 630]);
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

test('a Bengali card opens the current home without printed-board wording', async ({ page }) => {
  await page.goto('/bn/listing/s-104?via=card');
  await expect(page.getByText('শেয়ার করা বাসার সর্বশেষ তথ্য')).toBeVisible();
  await expect(page.locator('meta[property="og:url"]')).toHaveAttribute(
    'content',
    /\/bn\/listing\/s-104$/,
  );
  await expect(page.locator('meta[property="og:locale"]')).toHaveAttribute('content', 'bn_BD');
});

test('trying a personal budget never rewrites the listed receipt', async ({ page }) => {
  await page.goto('/en/listing/s-104/cost');
  await page.getByText('Try my own budget').click();
  const plan = page.locator('article details');
  const budget = plan.getByLabel('Monthly budget (৳)');
  await budget.fill('৭,০০০');
  await expect(plan).toContainText('Add the missing bills');
  const bill = plan.getByLabel('Utilities (৳)');
  await bill.fill('800');
  await expect(plan).toContainText('৳19,300');
  await expect(plan).toContainText('Over budget by ৳300 a month.');
  await expect(page.locator('article section').first()).toContainText('from ৳6,500');
  await page.emulateMedia({ media: 'print' });
  await expect(plan).toBeHidden();
  await page.emulateMedia({ media: 'screen' });
  await bill.fill('-1');
  await expect(bill).toHaveAttribute('aria-invalid', 'true');
  await expectNoAxeViolations(page);
  await plan.getByRole('button', { name: 'Clear estimates' }).click();
  await expect(budget).toHaveValue('');
  await expect(bill).toHaveValue('');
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
  await page.evaluate(() => {
    const key = 'findspace:offline:1';
    const row = JSON.parse(localStorage.getItem(key) ?? '[]')[0];
    localStorage.setItem(
      key,
      JSON.stringify([
        { ...row, price: 'previous price' },
        row,
        { ...row, id: 's-101', at: Date.now() - 7 * 86400000 },
      ]),
    );
  });
  await page.reload();
  await page.getByRole('button', { name: 'Update offline copy' }).click();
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
    await expect(page.locator('article')).toHaveCount(1);
    await expect(page.locator('article')).toContainText('৳6,500');
    await page.goto('/offline.html?lang=bn');
    await expect(page.locator('html')).toHaveAttribute('lang', 'bn');
    await expect(page.locator('article a')).toHaveAttribute('href', '/bn/listing/s-104');
    await page.goto('/en/listing/s-104');
    await page.getByRole('button', { name: 'Remove' }).click();
    await expect(page.locator('article')).toHaveCount(0);
  } finally {
    await context.setOffline(false);
  }
  await page.getByRole('button', { name: 'Try again' }).click();
  await expect(keep).toBeEnabled();
});

test('in-app preferences persist by topic and can be restored', async ({ page }) => {
  await signedIn(page);
  await page.goto('/en/me/notifications');
  const settings = page.getByText('Choose updates', { exact: true });
  await settings.click();
  const messages = page.getByRole('checkbox', { name: 'Messages', exact: true });
  await expect(messages).toBeChecked();
  await messages.click();
  await expect(messages).not.toBeChecked();
  await page.reload();
  await settings.click();
  await expect(messages).not.toBeChecked();
  await expect(page.getByRole('checkbox', { name: 'Visits', exact: true })).toBeChecked();
  await expectNoAxeViolations(page);
  await messages.click();
  await expect(messages).toBeChecked();
});

test('a private visit update can be filtered, marked and dismissed', async ({ page, browser }) => {
  await signedIn(page);
  const other = await browser.newContext();
  try {
    const host = await other.newPage();
    await signedInAsLister(host);
    const when = new Date();
    // Pick a legal local hour guaranteed to be in the next 24 hours.
    when.setUTCMinutes(0, 0, 0);
    do {
      when.setUTCHours(when.getUTCHours() + 1);
    } while (
      when.getTime() < Date.now() + 1800000 ||
      when.getUTCHours() < 2 ||
      when.getUTCHours() > 13
    );
    const thread = (await call(page.request, 'POST', '/v1/listings/s-101/visits', {
      at: when.toISOString(),
    })) as { id: string; messages: { id: number }[] };
    await call(
      host.request,
      'POST',
      '/v1/me/messages/' + thread.id + '/visits/' + thread.messages[0]?.id,
      { state: 'agreed' },
    );
    await page.goto('/en/me/notifications');
    await page.getByRole('combobox', { name: 'Filter updates' }).selectOption('visit');
    await expect(page.getByText('Your visit plan has an update')).toBeVisible();
    await page.getByRole('button', { name: 'Mark as read', exact: true }).click();
    await expect(page.getByRole('button', { name: 'Mark as unread' })).toBeEnabled();
    await page.getByText('Unread only').click();
    await expect(page.getByText('No updates here yet.')).toBeVisible();
    await page.getByText('Unread only').click();
    await page.getByRole('button', { name: 'Dismiss' }).click();
    await expect(page.getByText('No updates here yet.')).toBeVisible();
    await expectNoAxeViolations(page);
    const conversation = '/en/messages/' + thread.id;
    await page.goto(conversation);
    const calendar = page.getByRole('link', { name: /Add to calendar/ });
    const utc = when.toISOString().replace(/[-:]/g, '').replace('.000Z', 'Z');
    await expect(calendar).toHaveAttribute('href', /data:text\/calendar/);
    expect(decodeURIComponent((await calendar.getAttribute('href')) ?? '')).toContain(
      'DTSTART:' + utc,
    );
    const downloading = page.waitForEvent('download');
    await calendar.click();
    const event = await downloading;
    expect(event.suggestedFilename()).toBe('FindSpace-visit.ics');
    expect(await event.failure()).toBeNull();
    const contents = await readFile(await event.path(), 'utf8');
    expect(contents).toContain('DTSTART:' + utc + '\r\n');
    expect(contents).toContain('CLASS:PRIVATE');
    expect(contents).not.toContain(thread.id);
    await page.getByRole('button', { name: 'Check before leaving' }).click();
    await expect(page.getByText(/Waiting for the owner to confirm vacancy/).first()).toBeVisible();
    await host.goto(conversation);
    await host.getByRole('button', { name: 'Still vacant', exact: true }).click();
    await expect(host.getByText(/I confirmed the place is still vacant/).last()).toBeVisible();
    await page.reload();
    await expect(page.getByText(/The owner reconfirmed vacancy/).first()).toBeVisible();
  } finally {
    await other.close();
  }
});
test('the host can inspect activity without confusing zero views with a missing response', async ({
  page,
}) => {
  await signedIn(page, { places: [{ category: 'seat', rent: 4500 }] });
  await page.goto('/en/host');
  await page.getByRole('button', { name: 'Insights', exact: true }).click();
  await expect(page.getByText('No activity in this period.')).toBeVisible();
  await expectNoAxeViolations(page);
});
