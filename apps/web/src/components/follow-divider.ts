/**
 * Coalesce pointer samples and ease toward the latest position. Use elapsed
 * time so a touch display and a mouse feel similar at different refresh rates.
 */
export function followDivider(
  initial: number,
  width: number,
  root: HTMLElement,
  draw: (size: number) => void,
) {
  const reduced = matchMedia('(prefers-reduced-motion: reduce)');
  const adjustGrid = preserveRow(root, reduced);
  let current = initial;
  let target = current;
  let previous = 0;
  let frame = 0;

  function tick(now: number) {
    const elapsed = previous ? now - previous : 16;
    const remaining = (target - current) * Math.exp(-elapsed / 24);
    // Bound pointer lag on quick sweeps, then land exactly on the saved split.
    const pixels = (remaining * width) / 100;
    current =
      reduced.matches || Math.abs(pixels) < 0.35
        ? target
        : target - (Math.max(-18, Math.min(18, pixels)) * 100) / width;
    draw(Math.round(current * 1000) / 1000);
    frame = current === target ? 0 : requestAnimationFrame(tick);
    previous = frame ? now : 0;
  }

  return {
    adjustGrid,
    moving: () => frame !== 0,
    move(next: number) {
      target = next;
      if (!frame && target !== current) frame = requestAnimationFrame(tick);
    },
    stop() {
      cancelAnimationFrame(frame);
      frame = 0;
    },
  };
}

/** Keep the reader's row in view across auto-fill column changes, even
 * when the browser chooses a different scroll anchor after reflow. */
function preserveRow(root: HTMLElement, reduced: MediaQueryList) {
  const first = root.querySelector<HTMLElement>('[data-result-index]');
  const grid = first?.parentElement;
  if (!first || !grid) return;
  const cards = Array.from(grid.children);
  const anchor = cards.find((card) => card.getBoundingClientRect().bottom > innerHeight / 4);
  if (!anchor) return;

  const columns = () => getComputedStyle(grid).gridTemplateColumns.split(' ').length;
  let count = columns();
  let previous = anchor.getBoundingClientRect();
  return () => {
    if (!anchor.isConnected) return;
    const next = columns();
    const current = anchor.getBoundingClientRect();
    if (next !== count && current.width && current.height) {
      const delta = current.top - previous.top;
      if (grid.getBoundingClientRect().top < 0 && Math.abs(delta) > 1) {
        window.scrollBy({ top: delta, behavior: 'instant' });
      }
      if (!reduced.matches) easeColumns(cards, count, next, previous, current);
      count = next;
      previous = anchor.getBoundingClientRect();
    } else previous = current;
  };
}

// Animate the visible row widths only when the grid reflows. Scaling the
// entire card also stretches type and competes with WebGL for compositing.
function easeColumns(cards: Element[], before: number, after: number, from: DOMRect, to: DOMRect) {
  const visible = [];
  for (const [index, card] of cards.entries()) {
    const rect = card.getBoundingClientRect();
    if (rect.top > innerHeight) break;
    if (rect.bottom > 0 && card.firstElementChild) {
      visible.push({ article: card.firstElementChild, column: index % after });
    }
  }
  for (const { article, column } of visible) {
    // The new column fades in as its neighbours give it space.
    const added = column >= before;
    const offset = added ? 0 : column * (from.width - to.width);
    const width = added ? 100 : (100 * from.width) / to.width;
    article.animate(
      [
        { left: offset + 'px', width: width + '%', opacity: added ? 0 : 0.9 },
        { left: '0px', width: '100%', opacity: 1 },
      ],
      { duration: 220, easing: 'ease-in-out' },
    );
  }
}
