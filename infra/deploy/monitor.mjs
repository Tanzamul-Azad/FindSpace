import { appendFileSync } from 'node:fs';
import { pathToFileURL } from 'node:url';
import { setTimeout as sleep } from 'node:timers/promises';

export function originOf(domain) {
  if (
    !domain ||
    domain.length > 253 ||
    !/\.[a-z]{2,63}$/i.test(domain) ||
    !domain.split('.').every((label) => /^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$/i.test(label))
  ) {
    throw new Error('Configure one public DNS hostname');
  }
  return 'https://' + domain;
}

const checks = {
  '/api/v1/ready': (body) => body.length === 0,
  '/api/v1/health': (body) => JSON.parse(body).status === 'ok',
  '/api/v1/listings/count': (body) => {
    const { total } = JSON.parse(body);
    return Number.isSafeInteger(total) && total >= 0;
  },
  '/en': (body) => /<html\b[^>]*\blang="en"/i.test(body),
  '/bn/search': (body) => /<html\b[^>]*\blang="bn"/i.test(body),
  '/manifest.webmanifest': (body) => {
    const manifest = JSON.parse(body);
    return manifest.start_url === '/en' && manifest.icons.some((icon) => icon.sizes === '512x512');
  },
};

export async function probe(origin, request = fetch, delay = sleep) {
  return Promise.all(
    Object.entries(checks).map(async ([path, check]) => {
      const start = Date.now();
      let reason;
      for (let attempt = 1; attempt <= 3; attempt++) {
        try {
          const res = await request(origin + path, {
            redirect: 'manual',
            signal: AbortSignal.timeout(12000),
            headers: { 'Cache-Control': 'no-cache' },
          });
          if (res.status !== 200) {
            reason = 'HTTP ' + res.status;
            await res.body?.cancel();
          } else if (check(await res.text())) {
            return { path, ok: true, attempt, ms: Date.now() - start };
          } else {
            reason = 'Unexpected content';
          }
        } catch {
          reason = 'Transport or format error';
        }
        if (attempt < 3) await delay(1000 * attempt);
      }
      return { path, ok: false, reason, ms: Date.now() - start };
    }),
  );
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const results = await probe(originOf(process.env.DOMAIN));
  const summary = results
    .map(
      (r) =>
        '- ' +
        r.path +
        ' · ' +
        (r.ok ? 'OK on attempt ' + r.attempt : r.reason) +
        ' · ' +
        r.ms +
        'ms',
    )
    .join('\n');
  console.log(summary);
  if (process.env.GITHUB_STEP_SUMMARY)
    appendFileSync(process.env.GITHUB_STEP_SUMMARY, summary + '\n');
  if (!results.every((r) => r.ok)) process.exitCode = 1;
}
