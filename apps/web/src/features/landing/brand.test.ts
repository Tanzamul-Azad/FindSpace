import { readFileSync } from 'node:fs';
import { expect, it } from 'vitest';
import { locales } from '@findspace/i18n/locales';
import manifest from '../../app/manifest';

it('keeps both wordmarks, the roof icon and the colour tokens aligned', () => {
  const css = readFileSync('../../packages/ui/src/styles.css', 'utf8');
  for (const [file, box, colours] of [
    ['findspace', '-1 -35 473 125', ['ink', 'blue']],
    ['findspace-inverse', '-1 -35 473 125', ['sky']],
    ['findspace-icon', '-30.5 -30 108 108', ['ink']],
  ] as const) {
    const svg = readFileSync('public/icons/' + file + '.svg', 'utf8');
    expect(svg).toContain('viewBox="' + box + '"');
    // The window and inverse lettering are fixed artwork colours, independent of theme.
    expect(svg.toLowerCase()).toContain(file === 'findspace-inverse' ? '#f7faff' : '#2178dc');
    for (const colour of colours) {
      const token = css.match(new RegExp('--color-wordmark-' + colour + ': (#[a-f0-9]{6});'))?.[1];
      expect(token).toBeDefined();
      expect(svg.toLowerCase()).toContain(token);
    }
  }
  const link = readFileSync('src/components/wordmark.module.css', 'utf8');
  expect(link).toContain('aspect-ratio: 473 / 125');
  expect(link).toContain('1.618034');
});

it.each(locales)('keeps the hero and footer promise consistent (%s)', async (locale) => {
  const { landing } = (await import(`../../../../../packages/i18n/messages/landing.${locale}.json`))
    .default;
  const site = (await import(`../../../../../packages/i18n/messages/site.${locale}.json`)).default;
  expect(site.footer.tagline).toBe(landing.footer.brand);
  const { line1, line2 } = landing.hero.scenes.words.city;
  expect(landing.footer.brand.startsWith(line1 + ' ' + line2)).toBe(true);
});

it('keeps the light and inverse outlines in exactly the same position', () => {
  function geometry(name: string) {
    const xml = readFileSync('public/icons/' + name + '.svg', 'utf8');
    const svg = new DOMParser().parseFromString(xml, 'image/svg+xml');
    expect(svg.querySelector('parsererror')).toBeNull();
    const shapes = Array.from(svg.querySelectorAll('path, rect, circle, polygon, g'));
    expect(shapes.length).toBeGreaterThan(0);
    return shapes.map((el) => [
      el.tagName,
      ...['d', 'points', 'transform', 'x', 'y', 'width', 'height', 'cx', 'cy', 'r'].map((name) =>
        el.getAttribute(name),
      ),
    ]);
  }
  expect(geometry('findspace-inverse')).toEqual(geometry('findspace'));
});

it('ships real square install icons at the sizes declared for each surface', () => {
  function size(path: string) {
    const png = readFileSync(path);
    expect(png.toString('ascii', 12, 16)).toBe('IHDR');
    return [png.readUInt32BE(16), png.readUInt32BE(20)].join('x');
  }
  const icons = manifest().icons;
  expect(icons).toEqual(
    expect.arrayContaining([
      expect.objectContaining({ purpose: 'maskable', sizes: '512x512' }),
      expect.objectContaining({ sizes: '192x192' }),
    ]),
  );
  for (const icon of icons ?? []) {
    if (icon.type === 'image/png') expect(size('public' + icon.src)).toBe(icon.sizes);
  }
  expect(size('src/app/[lang]/icon.png')).toBe('64x64');
  expect(size('src/app/[lang]/apple-icon.png')).toBe('180x180');
});
