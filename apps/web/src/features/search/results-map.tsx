'use client';

import { useEffect, useEffectEvent, useRef, useState } from 'react';
import maplibregl, { type ExpressionSpecification } from 'maplibre-gl';
import 'maplibre-gl/dist/maplibre-gl.css';
import { cn } from '@findspace/ui/cn';
import type { MapBlock, MapText } from './map-types';
import styles from './results-map.module.css';

const STYLE_URL = 'https://tiles.openfreemap.org/styles/positron';
/** Block circles are about 500 m across on the ground at every zoom (Dhaka's latitude). */
const BLOCK_RADIUS: ExpressionSpecification = [
  'interpolate',
  ['exponential', 2],
  ['zoom'],
  12,
  7.1,
  17,
  229,
];
/** Positron layers recoloured with the map tokens: layer, paint property, token (after `--color-map-`). */
const BASEMAP_PAINT: readonly [layer: string, property: string, token: string][] = [
  ['background', 'background-color', 'land'],
  ['landuse_residential', 'fill-color', 'residential'],
  ['park', 'fill-color', 'park'],
  ['landcover_wood', 'fill-color', 'wood'],
  ['water', 'fill-color', 'water'],
  ['waterway', 'line-color', 'waterway'],
  ['highway_minor', 'line-color', 'road'],
  ['highway_major_inner', 'line-color', 'road-major'],
  ['highway_motorway_inner', 'line-color', 'road-major'],
  ['building', 'fill-color', 'building'],
];
/** Prices closer than this, in pixels, would cover each other. */
const PRICE_ROOM = { x: 6, y: 36 };
const LIST_SELECTOR = '[data-results] [data-block]';

function setLinked(blockId: string | null) {
  for (const card of document.querySelectorAll<HTMLElement>(LIST_SELECTOR)) {
    card.dataset.linked = String(card.dataset.block === blockId);
  }
}

interface ResultsMapProps {
  blocks: MapBlock[];
  text: MapText;
  /**
   * Called when a block is chosen, before its cards come into view. The full-screen map closes itself
   * here, and the list then jumps to the card instead of scrolling the whole way.
   */
  onSelect?: () => void;
  /** Fills the screen edge to edge, without its own border. */
  full?: boolean;
  areaOnly?: boolean;
}

export default function ResultsMap(props: ResultsMapProps) {
  const [attempt, retry] = useState(0);
  return <MapCanvas key={attempt} {...props} retry={() => retry((n) => n + 1)} />;
}

function MapCanvas({
  blocks,
  text,
  onSelect,
  full = false,
  areaOnly,
  retry,
}: ResultsMapProps & { retry: () => void }) {
  const container = useRef<HTMLDivElement>(null);
  const [failed, setFailed] = useState(false);
  const [offline, setOffline] = useState(false);
  const select = useEffectEvent((blockId: string, reduceMotion: boolean) => {
    onSelect?.();
    const card = document.querySelector<HTMLElement>(`${LIST_SELECTOR}[data-block="${blockId}"]`);
    if (!card) {
      const target = blocks.find((item) => item.id === blockId);
      if (target) location.assign(target.href);
      return;
    }
    setLinked(blockId);
    card.querySelector<HTMLElement>('h2 a')?.focus({ preventScroll: true });
    card.scrollIntoView({
      behavior: reduceMotion || onSelect ? 'auto' : 'smooth',
      block: 'center',
    });
  });

  useEffect(() => {
    if (failed || !container.current || blocks.length === 0) return;
    const reduceMotion = matchMedia('(prefers-reduced-motion: reduce)').matches;
    const tokens = getComputedStyle(document.documentElement);
    const color = (name: string) => tokens.getPropertyValue(`--color-${name}`).trim();
    const navy = color('navy');
    const fail = () => {
      setOffline(!navigator.onLine);
      setFailed(true);
    };
    if (!navigator.onLine) {
      queueMicrotask(fail);
      return;
    }
    const bounds = boundsOf(blocks);
    const close = full
      ? container.current.closest('dialog')?.querySelector<HTMLElement>('[data-map-close]')
      : null;
    // Leave room for prices, the neighbourhood note and the controls.
    const fit = {
      padding: { top: 108, right: 72, bottom: full ? 124 : 64, left: 64 },
      maxZoom: 14.5,
      duration: 0,
    };
    let map: maplibregl.Map;
    try {
      map = new maplibregl.Map({
        container: container.current,
        style: STYLE_URL,
        bounds,
        fitBoundsOptions: fit,
        // Resize with the panel before paint, without the library's 50 ms throttle.
        trackResize: false,
        attributionControl: false,
        dragRotate: false,
        pitchWithRotate: false,
        fadeDuration: reduceMotion ? 0 : 300,
      });
    } catch {
      queueMicrotask(fail);
      return;
    }
    // On the left: the assistant's button is in the right corner.
    map.addControl(new maplibregl.AttributionControl({ compact: true }), 'bottom-left');
    const timer = window.setTimeout(fail, 12000);
    window.addEventListener('offline', fail);
    map.touchZoomRotate.disableRotation();
    map.addControl(new maplibregl.NavigationControl({ showCompass: false }), 'top-right');
    map.on('error', () => {
      if (!map.isStyleLoaded() || !navigator.onLine) fail();
    });

    const markers = new Map<string, HTMLButtonElement>();
    const highlight = (blockId: string | null) => {
      for (const [id, el] of markers) el.dataset.active = String(id === blockId);
      if (map.getLayer('blocks'))
        map.setFilter('blocks-active', ['==', ['get', 'id'], blockId ?? '']);
    };

    // Recolour as soon as the style is parsed, before tiles draw, so the grey base never shows.
    map.once('style.load', () => {
      for (const [layer, property, token] of BASEMAP_PAINT) {
        if (map.getLayer(layer)) map.setPaintProperty(layer, property, color(`map-${token}`));
      }
    });

    map.once('load', () => {
      window.clearTimeout(timer);
      map.addSource('blocks', {
        type: 'geojson',
        data: {
          type: 'FeatureCollection',
          features: blocks.map((b) => ({
            type: 'Feature',
            properties: { id: b.id },
            geometry: { type: 'Point', coordinates: [b.center[0], b.center[1]] },
          })),
        },
      });
      const circle = {
        'circle-radius': BLOCK_RADIUS,
        'circle-pitch-alignment': 'map' as const,
        'circle-color': navy,
        'circle-stroke-color': navy,
      };
      map.addLayer({
        id: 'blocks',
        type: 'circle',
        source: 'blocks',
        paint: {
          ...circle,
          'circle-opacity': 0.16,
          'circle-stroke-width': 1,
          'circle-stroke-opacity': 0.6,
        },
      });
      map.addLayer({
        id: 'blocks-active',
        type: 'circle',
        source: 'blocks',
        filter: ['==', ['get', 'id'], ''],
        paint: { ...circle, 'circle-opacity': 0.26, 'circle-stroke-width': 1.5 },
      });
    });

    for (const block of areaOnly ? [] : blocks) {
      const el = document.createElement('button');
      el.type = 'button';
      el.className = styles.price ?? '';
      el.textContent = block.price;
      el.setAttribute('aria-label', block.label);
      el.addEventListener('mouseenter', () => highlight(block.id));
      el.addEventListener('mouseleave', () => highlight(null));
      el.addEventListener('click', () => select(block.id, reduceMotion));
      markers.set(block.id, el);
      new maplibregl.Marker({
        element: el,
        anchor: 'bottom',
        offset: [0, -6],
        subpixelPositioning: true,
      })
        .setLngLat([block.center[0], block.center[1]])
        .addTo(map);
    }

    // Keep a dot at the block when the price would overlap or run off the map.
    // A highlighted label may shift inward, but the block itself never moves.
    const widths = new Map([...markers].map(([id, el]) => [id, el.offsetWidth]));
    let resizing = false;
    const makeRoom = () => {
      if (resizing || !markers.size) return;
      const kept: { x: number; y: number; half: number }[] = [];
      const { clientWidth: width, clientHeight: height } = map.getContainer();
      // Read the real thumb target, including the device's bottom safe area.
      const closeTop = close?.offsetTop ?? height;
      const closeHalf = (close?.offsetWidth ?? 0) / 2;
      for (const block of blocks) {
        const el = markers.get(block.id);
        if (!el) continue;
        const { x, y } = map.project([block.center[0], block.center[1]]);
        const half = (widths.get(block.id) ?? 0) / 2;
        const outside = x < 0 || x > width || y < 0 || y > height;
        if (el.hidden !== outside) el.hidden = outside;
        if (outside) continue;
        const shift = Math.round(Math.max(half + 2, Math.min(width - half - 2, x)) - x);
        // The 32px price sits 6px above its anchor. Keep a 2px inset at the top.
        const down = Math.max(0, Math.ceil(40 - y));
        if (shift || down) el.style.setProperty('--nudge', shift + 'px ' + down + 'px');
        else el.style.removeProperty('--nudge');
        // A collapsed price needs a little extra room before reopening so
        // tiny reversals near a collision do not flash the same label.
        const margin = el.dataset.small === 'true' ? 3 : 0;
        const covered =
          x < half + 2 + margin ||
          x > width - half - 2 - margin ||
          (y > closeTop - margin && Math.abs(x - width / 2) < closeHalf + half + 6 + margin) ||
          y < 96 + margin ||
          y > height - 48 - margin ||
          kept.some(
            (other) =>
              Math.abs(other.x - x) < other.half + half + PRICE_ROOM.x + margin &&
              Math.abs(other.y - y) < PRICE_ROOM.y + margin,
          );
        if (el.dataset.small !== String(covered)) el.dataset.small = String(covered);
        if (!covered) kept.push({ x, y, half });
      }
    };
    makeRoom();
    map.on('move', makeRoom);
    // Keep the whole search visible while resizing until the renter chooses a view.
    let autoFit = !areaOnly;
    map.on('movestart', (event) => {
      if (event.originalEvent) autoFit = false;
    });
    const host = map.getContainer();
    let width = host.clientWidth;
    let height = host.clientHeight;
    const observer = new ResizeObserver(() => {
      const w = host.clientWidth;
      const h = host.clientHeight;
      if (!w || !h || (width === w && height === h)) return;
      width = w;
      height = h;

      // Both operations emit move events. Place labels just once, using the
      // final camera, and draw the new canvas in the same paint as the cards.
      resizing = true;
      try {
        map.resize();
        if (autoFit) map.fitBounds(bounds, fit);
      } finally {
        resizing = false;
      }
      makeRoom();
      map.redraw();
    });
    observer.observe(host);

    const onPointer = (event: Event) => {
      const card = (event.target as Element | null)?.closest<HTMLElement>(LIST_SELECTOR);
      highlight(event.type === 'pointerover' && card ? (card.dataset.block ?? null) : null);
    };
    const list = areaOnly ? null : document.querySelector('[data-results]');
    list?.addEventListener('pointerover', onPointer);
    list?.addEventListener('pointerleave', onPointer);

    return () => {
      observer.disconnect();
      list?.removeEventListener('pointerover', onPointer);
      list?.removeEventListener('pointerleave', onPointer);
      window.clearTimeout(timer);
      window.removeEventListener('offline', fail);
      if (!areaOnly) setLinked(null);
      map.remove();
    };
  }, [blocks, failed, areaOnly, full]);

  if (failed)
    return (
      <div
        className={cn(
          'flex h-full flex-col items-start gap-3 overflow-auto bg-tint-sky px-5 pt-5 text-navy md:px-7 md:pt-7',
          full ? 'pb-40' : 'rounded-lg pb-5 md:pb-7',
        )}
      >
        <h3 className="text-xl">{text.label}</h3>
        <p role="status" className="text-sm">
          {offline ? text.offline : text.failed}
        </p>
        <button
          type="button"
          onClick={retry}
          className="min-h-11 shrink-0 rounded-sm bg-navy px-4 text-sm text-canvas"
        >
          {text.retry}
        </button>
        <ul className="w-full divide-y divide-line-strong">
          {blocks.map((block) => (
            <li key={block.id}>
              <a
                href={block.href}
                className="inline-flex min-h-12 w-full items-center py-2 text-sm underline underline-offset-4"
                onClick={(e) => {
                  const target = document.querySelector<HTMLElement>(
                    `${LIST_SELECTOR}[data-block="${block.id}"] h2 a`,
                  );
                  if (areaOnly || !target) return;
                  e.preventDefault();
                  onSelect?.();
                  target.focus({ preventScroll: true });
                  target.scrollIntoView({ block: 'center' });
                }}
              >
                {block.label}
              </a>
            </li>
          ))}
        </ul>
      </div>
    );

  return (
    <figure
      className={cn(
        'relative h-full overflow-hidden bg-tint-sky',
        !full && 'rounded-lg border border-line',
        styles.map,
      )}
    >
      <div ref={container} role="region" aria-label={text.label} className="h-full w-full" />
      <figcaption className="pointer-events-none absolute top-3 left-3 z-10 max-w-[calc(100%-4.75rem)] rounded-2xl bg-surface/90 px-3 py-1.5 text-xs text-balance text-muted">
        {offline ? text.offline : text.approx}
      </figcaption>
    </figure>
  );
}

function boundsOf(blocks: MapBlock[]): [[number, number], [number, number]] {
  const lngs = blocks.map((b) => b.center[0]);
  const lats = blocks.map((b) => b.center[1]);
  return [
    [Math.min(...lngs), Math.min(...lats)],
    [Math.max(...lngs), Math.max(...lats)],
  ];
}
