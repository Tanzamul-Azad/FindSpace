import { expect, test } from '@playwright/test';
import { newPhone } from './accounts';

test('a public challenge can be dismissed and retried without duplicating the sign-in', async ({
  page,
}) => {
  await page.setViewportSize({ width: 360, height: 740 });
  let scriptLoads = 0;
  let submissions = 0;
  let pending: { key: string; body: string | null } | undefined;
  await page.route('https://challenges.cloudflare.com/**', (route) => {
    scriptLoads++;
    return route.fulfill({
      contentType: 'text/javascript',
      body: `
      window.turnstile = {
        render(el, options) {
          if(options.action !== 'otp' || options.sitekey !== 'public-fixture' || options.size !== 'compact') throw Error();
          const check = document.createElement('button');
          check.textContent = 'Complete verification';
          check.onclick = () => options.callback('test-response');
          el.append(check);
          return 'test-id';
        },
        remove() {}
      };`,
    });
  });
  await page.route('**/v1/auth/otp/request', async (route) => {
    const request = route.request();
    const headers = request.headers();
    const attempt = { key: headers['idempotency-key']!, body: request.postData() };
    if (!headers['x-turnstile-token']) {
      pending = attempt;
      return route.fulfill({
        status: 403,
        json: { code: 'CHECK_REQUIRED', status: 403, siteKey: 'public-fixture', action: 'otp' },
      });
    }
    expect(headers['x-turnstile-token']).toBe('test-response');
    expect(attempt.key).toBeTruthy();
    expect(attempt).toEqual(pending);
    submissions++;
    return route.continue();
  });
  await page.goto('/en/signin');
  await page.getByRole('textbox', { name: 'Mobile number' }).fill(newPhone());
  expect(scriptLoads).toBe(0);
  const submit = page.getByRole('main').getByRole('button', { name: 'Continue', exact: true });
  await submit.click();
  const dialog = page.getByRole('dialog', { name: 'Verify you are human' });
  await expect(dialog.getByText('Complete verification')).toBeVisible();
  await dialog.getByRole('button', { name: 'Cancel' }).click();
  await expect(dialog).toHaveCount(0);
  expect(submissions).toBe(0);
  await submit.click();
  await dialog.getByText('Complete verification').click();
  await expect(page).toHaveURL(/step=code/);
  await expect(dialog).toHaveCount(0);
  expect(submissions).toBe(1);
  expect(scriptLoads).toBe(1);
});
