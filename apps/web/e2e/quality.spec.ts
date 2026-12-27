import { expect, test, type Locator } from '@playwright/test';

async function ready(control: Locator) {
  await expect
    .poll(() => control.evaluate((el) => Object.keys(el).some((key) => key.startsWith('__react'))))
    .toBe(true);
}

test('a constrained device keeps search without background video or a 3D download', async ({
  page,
}) => {
  await page.addInitScript(() => {
    Object.defineProperty(navigator, 'deviceMemory', { value: 2 });
  });
  await page.goto('/bn');
  await expect(page.locator('html')).toHaveClass(/no-3d/);
  await expect(page.locator('.hero video[src]')).toHaveCount(0);
  await expect(page.locator('.preloader')).toBeHidden();
  await expect(page.locator('#deckEl .card').first()).toBeVisible();
  await expect(page.locator('form.search:visible button.go')).toBeEnabled();
});

test('keyboard gallery navigation retains focus and only loads nearby slides', async ({ page }) => {
  await page.emulateMedia({ reducedMotion: 'reduce' });
  await page.goto('/en/listing/s-101');
  const track = page.locator('ul.snap-x');
  await ready(track);
  await expect(track.locator('img')).toHaveCount(2);
  await track.focus();
  await track.press('End');
  await expect(track.getByRole('listitem').last()).toBeInViewport({ ratio: 0.9 });
  await expect(track).toBeFocused();
  await track.press('Home');
  await expect(track.getByRole('listitem').first()).toBeInViewport({ ratio: 0.9 });
});

test('a search keeps its input through a server failure and retries once', async ({ page }) => {
  let requests = 0;
  await page.route('**/api/v1/describe-search', (route) => {
    requests++;
    return requests === 1
      ? route.fulfill({ status: 503, json: {} })
      : route.fulfill({ json: { params: 'type=room', unused: [] } });
  });
  await page.goto('/en/search');
  const box = page.getByRole('searchbox', { name: 'Say what you need in your own words' });
  await expect(box.locator('..').getByRole('button')).toBeEnabled();
  await box.fill('   ');
  await box.press('Enter');
  await expect(box).toHaveAttribute('aria-invalid', 'true');
  expect(requests).toBe(0);
  await box.fill('room');
  await box.press('Enter');
  await expect(page.getByRole('alert').filter({ hasText: 'Search failed' })).toBeVisible();
  await expect(box).toHaveValue('room');
  await page.getByRole('button', { name: 'Retry', exact: true }).click();
  await expect(page).toHaveURL(/\/en\/search\?type=room$/);
  expect(requests).toBe(2);
});

test('double submit sends one campaign and retains input on failure', async ({ page }) => {
  let requests = 0;
  await page.route('**/api/v1/advertising-proposals', (route) => {
    requests++;
    return route.fulfill({ status: 503, json: {} });
  });
  await page.goto('/en/advertise');
  const form = page.locator('form').filter({ has: page.locator('[name="organization"]') });
  await expect(form.locator('button[type=submit]')).toBeEnabled();
  for (const [name, value] of Object.entries({
    organization: 'Example',
    name: 'Example',
    email: 'test@example.test',
    area: 'Rampura',
    proposal: 'Sample proposal for test',
  })) {
    await form.locator('[name="' + name + '"]').fill(value);
  }
  await form.evaluate((node: HTMLFormElement) => {
    node.requestSubmit();
    node.requestSubmit();
  });
  await expect(form.getByRole('alert')).toBeVisible();
  await expect(form.locator('[name="proposal"]')).toHaveValue('Sample proposal for test');
  expect(requests).toBe(1);
});

test('the review step identifies invalid dates and malformed owner phone numbers', async ({
  page,
}) => {
  await page.goto('/bn/list/review');
  const day = page.locator('[name="available"]');
  await expect(day).toHaveAttribute('min', /^\d{4}-\d{2}-\d{2}$/);
  await day.fill('2001-01-01');
  await page.locator('[name="authority"]').last().check();
  const phone = page.locator('main input[type="tel"]');
  await phone.fill('০১২');
  await page.getByRole('main').locator('form button[type=submit]').click();
  await expect(phone).toHaveAttribute('aria-invalid', 'true');
  await expect(day).toHaveAttribute('aria-invalid', 'true');
  await phone.fill('০১৭১২৩৪৫৬৭৮');
  await expect(phone).toHaveAttribute('aria-invalid', 'false');
  await expect(day).toHaveValue('2001-01-01');
});

test('client-only forms stay closed while their scripts are unavailable', async ({ page }) => {
  await page.route('**/_next/**/*.js*', (route) => route.abort());
  for (const path of ['/bn/list/place', '/en/advertise']) {
    await page.goto(path, { waitUntil: 'domcontentloaded' });
    const submit = page.getByRole('main').locator('form button[type="submit"]');
    await expect(submit).toBeDisabled();
    await expect(page).toHaveURL(path);
  }
});

test('the bilingual cover can be paused and resumed by touch or keyboard', async ({ page }) => {
  await page.emulateMedia({ reducedMotion: 'no-preference' });
  await page.addInitScript(() => {
    Object.defineProperty(navigator, 'hardwareConcurrency', { value: 8 });
    Object.defineProperty(navigator, 'deviceMemory', { value: 8 });
    Object.defineProperty(navigator, 'connection', { value: { effectiveType: '4g' } });
  });
  await page.goto('/en');
  const pause = page.getByRole('button', { name: 'Pause the pictures' });
  await expect(pause).toBeInViewport({ timeout: 15000 });
  await pause.click();
  await page.getByRole('button', { name: 'Play the pictures' }).focus();
  await page.keyboard.press('Enter');
  await expect(pause).toBeVisible();
});
