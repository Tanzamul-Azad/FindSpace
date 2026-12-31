import { expect, test, type Page } from '@playwright/test';

const divider = (page: Page) => page.getByRole('separator', { name: /Drag left|বামে টানুন/ });
const map = (page: Page) => page.locator('main aside');
const cards = (page: Page) => page.locator('[data-result-index]');
const columns = (page: Page) =>
  cards(page).evaluateAll(
    (items) =>
      items.filter(
        (item) => item.getBoundingClientRect().top === items[0]!.getBoundingClientRect().top,
      ).length,
  );

async function drag(page: Page, distance: number, cancel = false) {
  const grip = await divider(page).boundingBox();
  if (!grip) throw Error('Missing divider');
  const x = grip.x + grip.width / 2;
  const y = grip.y + grip.height / 2;
  await page.mouse.move(x, y);
  await page.mouse.down();
  await page.mouse.move(x + distance, y, { steps: 6 });
  if (cancel) await page.keyboard.press('Escape');
  await page.mouse.up();
  // The cookie stores the destination on release. The painted split may
  // still be catching up, especially on a fast sweep.
  if (!cancel) {
    const saved = (await page.context().cookies()).find((c) => c.name === 'panel-map')?.value;
    if (saved && saved !== 'closed')
      await expect(divider(page)).toHaveAttribute('aria-valuenow', saved);
  }
}

test.beforeEach(async ({ page }) => {
  // Layout testing does not require an external tile service.
  await page.addInitScript(() =>
    Object.defineProperty(navigator, 'connection', { value: { saveData: true } }),
  );
});

test('the map scales in both directions and makes room for cards before folding', async ({
  page,
  isMobile,
}) => {
  test.skip(isMobile, 'Side-by-side view only');
  await page.setViewportSize({ width: 1280, height: 840 });
  await page.goto('/en/search');
  const panel = map(page);
  await expect(panel.getByRole('button', { name: 'Map', exact: true })).toBeVisible();
  await page.evaluate(() => window.scrollTo({ top: 1300, behavior: 'instant' }));
  const initial = await panel.boundingBox();
  if (!initial) throw Error('No results map');
  await expect.poll(() => columns(page)).toBe(2);
  const firstWidth = await cards(page)
    .first()
    .evaluate((e) => e.clientWidth);
  await drag(page, 45);
  await expect
    .poll(() =>
      cards(page)
        .first()
        .evaluate((e) => e.clientWidth),
    )
    .toBeGreaterThan(firstWidth);
  await expect.poll(() => columns(page)).toBe(2);
  await drag(page, 85);
  await expect.poll(() => columns(page)).toBe(3);
  const small = await panel.boundingBox();
  if (!small) throw Error('Map collapsed too early');
  expect(small.width).toBeCloseTo(initial.width - 130, 0);
  expect(small.height / initial.height).toBeCloseTo(small.width / initial.width, 2);
  await drag(page, -100, true);
  await expect.poll(async () => (await panel.boundingBox())?.width).toBeCloseTo(small.width, 0);
  await drag(page, -175);
  await expect.poll(async () => (await panel.boundingBox())?.width).toBeGreaterThan(initial.width);
  await divider(page).dblclick();
  await expect(divider(page)).toHaveAttribute('aria-valuenow', '64');
  await drag(page, 230);
  await expect(panel).toHaveCount(0);
  const restore = page.getByRole('button', { name: 'Show map', exact: true });
  await expect(restore).toBeInViewport();
  await restore.click();
  await expect.poll(async () => (await panel.boundingBox())?.width).toBeCloseTo(initial.width, 0);
  await expect.poll(() => columns(page)).toBe(2);
});

test('a remembered map split resets on reopen and leaves the phone map independent', async ({
  page,
  isMobile,
}) => {
  await page.route('https://tiles.openfreemap.org/**', (route) => route.abort());
  if (!isMobile) {
    await page.setViewportSize({ width: 1024, height: 768 });
    await page.goto('/bn/search');
    await expect(map(page).getByRole('button')).toBeVisible();
    const split = divider(page);
    await split.press('ArrowRight');
    await expect(split).toHaveAttribute('aria-valuenow', '67');
    await page.reload();
    await expect(map(page).getByRole('button')).toBeVisible();
    await expect(split).toHaveAttribute('aria-valuenow', '67');
    await split.press('End');
    await expect.poll(async () => (await map(page).boundingBox())?.width).toBeCloseTo(256, 0);
    await split.press('Enter');
    const show = page.getByRole('button', { name: 'ম্যাপ দেখুন', exact: true });
    await expect(show).toBeFocused();
    await show.press('Enter');
    await expect(split).toHaveAttribute('aria-valuenow', '64');
    await page.getByRole('button', { name: 'ম্যাপ লুকান' }).click();
    await expect(show).toBeVisible();
    await page.setViewportSize({ width: 768, height: 900 });
  }
  await page.goto('/en/search');
  await expect(divider(page)).toHaveCount(0);
  await page.getByRole('button', { name: 'Map', exact: true }).click();
  const dialog = page.getByRole('dialog');
  await expect(dialog).toBeVisible();
  await dialog.getByRole('button', { name: 'Close map' }).click();
  await expect(dialog).toBeHidden();
  await expect(cards(page).first()).toBeVisible();
});

test('changing column count keeps the visible row in place and honours reduced motion', async ({
  page,
  isMobile,
}) => {
  test.skip(isMobile, 'The phone uses a separate map');
  await page.setViewportSize({ width: 1280, height: 900 });
  await page.emulateMedia({ reducedMotion: 'reduce' });
  await page.goto('/bn/search');
  await expect(divider(page)).toBeVisible();
  await expect.poll(() => columns(page)).toBe(2);
  await page.evaluate(async () => {
    await document.fonts.ready;
    window.scrollTo({ top: 1450, behavior: 'instant' });
  });
  const index = await cards(page).evaluateAll((items) =>
    items.findIndex((card) => card.getBoundingClientRect().bottom > innerHeight / 4),
  );
  expect(index).toBeGreaterThan(0);
  const item = cards(page).nth(index);
  for (const [distance, count] of [
    [128, 3],
    [-128, 2],
  ] as const) {
    await drag(page, distance);
    await expect.poll(() => columns(page)).toBe(count);
    await expect(item).toBeInViewport();
    expect(await item.locator('article').evaluate((el) => el.getAnimations().length)).toBe(0);
  }
  await drag(page, 95, true);
  await expect(divider(page)).toHaveAttribute('aria-valuenow', '64');
  await expect.poll(() => columns(page)).toBe(2);
});
