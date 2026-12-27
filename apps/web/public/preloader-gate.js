// This document script arms the cover before the landing renders.
(() => {
  const root = document.documentElement;
  const landing = `/${root.lang}`;
  if (location.pathname !== landing && location.pathname !== `${landing}/`) return;
  if (matchMedia('(prefers-reduced-motion: reduce)').matches || navigator.connection?.saveData)
    return;

  root.classList.add('pl-on');
  // Count the fail-open timeout from the cover's first frame. On a cold
  // connection the stylesheet may arrive well after this script.
  const guard = new AbortController();
  const startGuard = () => {
    guard.abort();
    setTimeout(() => root.classList.remove('pl-on'), 2400);
  };
  document.addEventListener(
    'animationstart',
    (event) => {
      if (event.animationName === 'pl-settle') startGuard();
    },
    { signal: guard.signal },
  );
  // Also release the page if the browser suppresses CSS animations.
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', startGuard, { signal: guard.signal });
  } else startGuard();
})();
