import { expect, test } from '@playwright/test';
import { expectNoAxeViolations } from './axe';

test('a To-Let board fits one sheet, with room for a number only when asked', async ({ page }) => {
  await page.goto('/en/listing/s-101/board');
  const board = page.getByRole('article');
  await expect(board).toContainText('টু-লেট');
  await expect(board.getByRole('img')).toBeVisible();
  await expect(board.getByRole('link')).toHaveAttribute('href', /\/bn\/listing\/s-101\?via=board$/);
  await expect(board.locator('.board-note')).toContainText(/[০-৯]{4}/);
  await expect(board.getByText('/ Phone')).toBeVisible();
  await page.getByLabel(/Leave a line/).uncheck();
  await expect(board.getByText('/ Phone')).toBeHidden();
  const over = await board.evaluate((sheet) => sheet.scrollHeight - sheet.clientHeight);
  expect(over).toBeLessThanOrEqual(1);
  await expectNoAxeViolations(page);
});
