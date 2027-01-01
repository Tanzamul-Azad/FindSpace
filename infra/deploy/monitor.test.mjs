import test from 'node:test';
import assert from 'node:assert/strict';
import { originOf, probe } from './monitor.mjs';

const origin = originOf('preview.example.org');
const bodies = {
  '/api/v1/ready': '',
  '/api/v1/health': '{"status":"ok"}',
  '/api/v1/listings/count': '{"total":0}',
  '/en': '<html lang="en">',
  '/bn/search': '<html class="page" lang="bn">',
  '/manifest.webmanifest': '{"start_url":"/en","icons":[{"sizes":"512x512"}]}',
};

test('only a DNS name, no protocol, paths or port', () => {
  for (const value of [
    '',
    '127.0.0.1',
    'localhost',
    'bad..site',
    '-edge.net',
    'x.org/a',
    'x.org:9',
    'https://x.org',
  ]) {
    assert.throws(() => originOf(value));
  }
});
test('recovers one temporary error, accepts empty inventory', async () => {
  let retry = true;
  const rows = await probe(
    origin,
    async (url, init) => {
      assert.equal(init.redirect, 'manual');
      if (retry) {
        retry = false;
        throw Error();
      }
      return new Response(bodies[new URL(url).pathname]);
    },
    async () => {},
  );
  assert.equal(rows.length, 6);
  assert.ok(rows.every((x) => x.ok));
  assert.equal(rows[0].attempt, 2);
});
test('rejects redirects, soft errors, private exception data and wrong locale', async () => {
  const cases = [
    'not empty',
    '{"status":"bad"}',
    '{"total":-1}',
    '<html lang="bn">',
    'private',
    'broken',
  ];
  const rows = await probe(
    origin,
    async (url) => {
      const i = Object.keys(bodies).indexOf(new URL(url).pathname);
      if (i === 5) throw Error('private');
      return new Response(cases[i], { status: i === 4 ? 302 : 200 });
    },
    async () => {},
  );
  assert.ok(rows.every((x) => !x.ok));
  assert.ok(!JSON.stringify(rows).includes('private'));
});
