// This document script arms the cover before the landing renders.
(() => {
  const root = document.documentElement;
  const landing = `/${root.lang}`;
  if (location.pathname !== landing && location.pathname !== `${landing}/`) return;
  const reducedMotion = matchMedia('(prefers-reduced-motion: reduce)');
  if (reducedMotion.matches || navigator.connection?.saveData) return;

  // The page paints underneath. Never hold it for the app bundle or a slow image.
  const maxCoverMs = 1100;
  const readyRate = 1.32;
  const controller = new AbortController();
  const { signal } = controller;
  let timeout;
  const clear = () => root.classList.remove('pl-on', 'pl-done');
  function reveal(skip = false) {
    if (signal.aborted) return;
    controller.abort();
    clearTimeout(timeout);
    if (skip || !root.classList.contains('pl-on')) return clear();
    root.classList.add('pl-done');
    setTimeout(clear, 200);
  }

  function guard() {
    if (!signal.aborted) timeout ??= setTimeout(() => reveal(true), maxCoverMs);
  }

  function start() {
    guard();
    const images = document.querySelectorAll('.hero-scene[data-on] img');
    const marks = document.querySelectorAll('.pl-roof, .pl-light');
    const assets = [document.fonts.ready, ...Array.from(images, (img) => img.decode())];
    // When the first scene is ready, speed up only the remaining frames.
    // Changing the rate preserves the roof position and the window's delay.
    void Promise.allSettled(assets).then(() => {
      if (signal.aborted) return;
      for (const mark of marks) {
        for (const animation of mark.getAnimations()) {
          if (animation.playState === 'running') animation.playbackRate = readyRate;
        }
      }
    });
  }

  root.classList.add('pl-on');
  // A page restored from the back/forward cache should never resume the cover.
  window.addEventListener('pagehide', () => reveal(true), { signal });
  reducedMotion.addEventListener('change', () => reveal(true), { signal });
  document.addEventListener(
    'animationstart',
    (event) => {
      if (event.animationName === 'pl-settle') start();
    },
    { signal },
  );
  document.addEventListener(
    'animationend',
    (event) => {
      if (event.animationName === 'pl-ignite') reveal();
    },
    { signal },
  );
  document.addEventListener(
    'animationcancel',
    (event) => {
      if (event.animationName === 'pl-ignite') reveal(true);
    },
    { signal },
  );
  for (const type of ['pointerdown', 'keydown', 'wheel']) {
    document.addEventListener(type, () => reveal(true), { capture: true, passive: true, signal });
  }
  // DOMContentLoaded can precede first paint by seconds on a cold browser. If animation
  // events are suppressed, start the same safety timer at the first render opportunity.
  const onReady = () => requestAnimationFrame(guard);
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', onReady, { signal });
  } else onReady();
})();
