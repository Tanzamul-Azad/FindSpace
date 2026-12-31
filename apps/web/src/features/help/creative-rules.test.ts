import { expect, it } from 'vitest';
import { cleanCreative, permittedFile, validFrame } from './creative-rules';

it('only lets small local JPEG, PNG and MP4 files reach the preview', () => {
  expect(permittedFile('image', { type: 'image/jpeg', size: 3_000_000 })).toBe(true);
  expect(permittedFile('image', { type: 'image/png', size: 3_000_001 })).toBe(false);
  expect(permittedFile('image', { type: 'image/svg+xml', size: 120 })).toBe(false);
  expect(permittedFile('video', { type: 'video/mp4', size: 0 })).toBe(false);
  expect(permittedFile('video', { type: 'video/mp4', size: 15_000_000 })).toBe(true);
  expect(permittedFile('video', { type: 'video/mp4', size: 15_000_001 })).toBe(false);
});
it('checks the actual aspect ratio and finite video length before submission', () => {
  expect(validFrame(854, 480, 6)).toBe(true);
  expect(validFrame(1920, 1080, 30)).toBe(true);
  for (const n of [NaN, Infinity, 5.99, 30.01]) expect(validFrame(1280, 720, n)).toBe(false);
  expect(validFrame(720, 1280, 10)).toBe(false);
  expect(validFrame(0, 0)).toBe(false);
});
it('keeps addresses, numbers and links out of a public headline', () => {
  for (const s of [
    'name@example.test',
    '০১৭১২ ৩৪৫ ৬৭৮',
    '０１７１２３４５６７８',
    'https://example.test',
    '০১৭১২\u200b৩৪৫৬৭৮',
    '01712/345–678',
    'shop.ex\u2060ample',
    '\u200b',
    '<b>',
  ])
    expect(cleanCreative(s)).toBe(false);
  expect(cleanCreative('বাসা বদলে ২০% ছাড়')).toBe(true);
});
