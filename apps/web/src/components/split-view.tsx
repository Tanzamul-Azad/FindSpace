'use client';

import {
  useId,
  useLayoutEffect,
  useRef,
  useState,
  type KeyboardEvent,
  type PointerEvent,
  type ReactNode,
} from 'react';
import { MoveHorizontal, PanelRightClose, PanelRightOpen } from 'lucide-react';
import { cn } from '@findspace/ui/cn';
import { rememberPanel, type PanelName } from '@/lib/panels';
import { smoothly } from '@/lib/smoothly';
import { followDivider } from './follow-divider';
import styles from './split-view.module.css';

const MAP_MIN = 256;
const MAP_RAIL = 44;
const FOLD_DISTANCE = 24;

interface SplitViewProps {
  name: PanelName;
  /** The remembered choice: the main side's share in percent, or "closed". */
  remembered: string | undefined;
  /** The main side's share in percent when nothing is remembered, and its limits. */
  share: number;
  min: number;
  max: number;
  main: ReactNode;
  side: ReactNode;
  text: { resize: string; hide: string; show: string };
  className?: string;
}

/**
 * Two panes with a divider that can be dragged, from 1024 px; below that the panes stack. Dragging
 * the divider to the edge, or the button on it, folds the side pane into a slim rail, which brings
 * it back. Arrow keys move the divider, Enter folds the pane and a double-click restores the split.
 */
export function SplitView({
  name,
  remembered,
  share,
  min,
  max,
  main,
  side,
  text,
  className,
}: SplitViewProps) {
  const id = useId();
  const frame = useRef<HTMLDivElement>(null);
  const map = name === 'map';
  const toggle = useRef<HTMLButtonElement>(null);
  const focusAfterToggle = useRef(false);
  const [open, setOpen] = useState(remembered !== 'closed');
  const [preferred, setPreferred] = useState(() => {
    const saved = Number(remembered);
    return saved >= min && saved <= max ? saved : share;
  });
  const [limit, setLimit] = useState(max);
  const size = Math.min(preferred, limit);
  const follow = useRef<ReturnType<typeof followDivider> | null>(null);
  const drag = useRef<{
    id: number;
    start: number;
    width: number;
    initial: number;
    next: number;
  } | null>(null);

  useLayoutEffect(() => () => follow.current?.stop(), []);
  useLayoutEffect(() => {
    follow.current?.adjustGrid?.();
    if (!drag.current && !follow.current?.moving()) follow.current = null;
  }, [size]);

  useLayoutEffect(() => {
    if (!map || !open || !frame.current) return;
    // Only the two panes share this space. The grip is a fixed touch target.
    const observer = new ResizeObserver(([entry]) => {
      const width = (entry?.contentRect.width ?? 0) - MAP_RAIL;
      if (width > 0) {
        const available = Math.floor(10000 * (1 - MAP_MIN / width)) / 100;
        setLimit(Math.max(share, Math.min(max, available)));
      }
    });
    observer.observe(frame.current);
    return () => observer.disconnect();
  }, [map, max, open, share]);

  useLayoutEffect(() => {
    if (focusAfterToggle.current) toggle.current?.focus({ preventScroll: true });
    focusAfterToggle.current = false;
  }, [open]);

  const clamp = (value: number) => Math.min(limit, Math.max(min, value));
  const keep = (next: number, settle = false) => {
    const value = clamp(Math.round(next * 100) / 100);
    if (settle && follow.current) {
      follow.current.move(value);
      if (!follow.current.moving()) follow.current = null;
    } else {
      follow.current?.stop();
      follow.current = null;
      setPreferred(value);
    }
    rememberPanel(name, String(value));
  };
  const fold = (closed: boolean) => {
    follow.current?.stop();
    follow.current = null;
    focusAfterToggle.current = true;
    smoothly(() => {
      if (map) setPreferred(share);
      setOpen(!closed);
    });
    rememberPanel(name, closed ? 'closed' : String(map ? share : size));
  };
  const onPointerDown = (event: PointerEvent<HTMLDivElement>) => {
    if (!event.isPrimary || event.button !== 0 || !frame.current || drag.current) return;
    const width = frame.current.clientWidth - (map ? MAP_RAIL : 0);
    if (width <= 0) return;
    if (map) {
      event.currentTarget.focus({ preventScroll: true });
      follow.current?.stop();
      follow.current = followDivider(size, width, frame.current, setPreferred);
    }
    event.currentTarget.setPointerCapture(event.pointerId);
    drag.current = { id: event.pointerId, start: event.clientX, width, initial: size, next: size };
  };
  const onPointerMove = (event: PointerEvent<HTMLDivElement>) => {
    const active = drag.current;
    if (!active || active.id !== event.pointerId) return;
    // Measure from the original grab point so the divider never jumps under the pointer.
    active.next = active.initial + ((event.clientX - active.start) * 100) / active.width;
    if (map && active.next > limit + (FOLD_DISTANCE * 100) / active.width) {
      drag.current = null;
      fold(true);
      return;
    }
    event.currentTarget.toggleAttribute('data-letting-go', active.next > limit + (map ? 0 : 8));
    if (follow.current) follow.current.move(clamp(active.next));
    else setPreferred(clamp(Math.round(active.next * 100) / 100));
  };
  const cancelDrag = (track: HTMLDivElement) => {
    const active = drag.current;
    if (!active) return;
    drag.current = null;
    follow.current?.stop();
    follow.current = null;
    track.removeAttribute('data-letting-go');
    if (track.hasPointerCapture(active.id)) track.releasePointerCapture(active.id);
    setPreferred(active.initial);
  };
  const onPointerUp = (event: PointerEvent<HTMLDivElement>) => {
    const active = drag.current;
    if (!active || active.id !== event.pointerId) return;
    drag.current = null;
    event.currentTarget.releasePointerCapture(event.pointerId);
    event.currentTarget.removeAttribute('data-letting-go');
    if (!map && active.next > limit + 8) {
      setPreferred(active.initial);
      fold(true);
    } else keep(active.next, map);
  };
  const onKeyDown = (event: KeyboardEvent<HTMLDivElement>) => {
    if (event.key === 'Escape' && drag.current) {
      cancelDrag(event.currentTarget);
      event.preventDefault();
      return;
    }
    const next = {
      ArrowLeft: size - 3,
      ArrowRight: size + 3,
      Home: min,
      End: limit,
    }[event.key];
    if (map && event.key === 'ArrowRight' && size >= limit) fold(true);
    else if (next !== undefined) keep(next);
    else if (event.key === 'Enter') fold(true);
    else return;
    event.preventDefault();
  };

  return (
    <div
      ref={frame}
      style={
        (map
          ? {
              '--feed': size + 'fr',
              '--map': 100 - size + 'fr',
              '--map-rail': MAP_RAIL + 'px',
              '--map-min': MAP_MIN + 'px',
              '--map-height': Math.min(100, ((100 - size) * 100) / (100 - share)) + '%',
            }
          : { '--main': size + '%' }) as React.CSSProperties & Record<`--${string}`, string>
      }
      className={cn(
        'lg:grid',
        open
          ? map
            ? styles.mapSplit
            : 'lg:grid-cols-[minmax(0,var(--main))_1.75rem_minmax(0,1fr)]'
          : 'lg:grid-cols-[minmax(0,1fr)_4.5rem] lg:gap-4',
        className,
      )}
    >
      <div className="@container min-w-0">{main}</div>
      {open && (
        <div className={cn('relative hidden lg:block', map && styles.rail)}>
          <div
            role="separator"
            aria-orientation="vertical"
            aria-label={text.resize}
            aria-controls={id}
            aria-valuemin={min}
            aria-valuemax={limit}
            aria-valuenow={size}
            tabIndex={0}
            title={text.resize}
            // Without this the browser starts dragging whatever text is selected.
            onMouseDown={(event) => event.preventDefault()}
            onPointerDown={onPointerDown}
            onPointerMove={onPointerMove}
            onPointerUp={onPointerUp}
            onPointerCancel={(event) => cancelDrag(event.currentTarget)}
            onLostPointerCapture={(event) => cancelDrag(event.currentTarget)}
            onDoubleClick={() => keep(share)}
            onKeyDown={onKeyDown}
            className={cn(
              'group/divider absolute inset-0 cursor-col-resize touch-none select-none focus-visible:outline-none',
              map && styles.track,
            )}
          >
            {map ? (
              <span className={styles.grip} aria-hidden="true">
                <MoveHorizontal className="size-5" strokeWidth={1.8} />
              </span>
            ) : (
              <span className="sticky top-[50dvh] mx-auto grid h-14 w-1.5 -translate-y-1/2 place-items-center rounded-full bg-line-strong transition-[background-color,scale] duration-200 ease-soft group-hover/divider:scale-x-150 group-hover/divider:bg-navy group-focus-visible/divider:bg-navy group-focus-visible/divider:outline-2 group-focus-visible/divider:outline-offset-4 group-focus-visible/divider:outline-navy group-active/divider:bg-navy group-data-letting-go/divider:bg-accent" />
            )}
          </div>
          <button
            type="button"
            ref={toggle}
            aria-expanded
            aria-controls={id}
            aria-label={text.hide}
            title={text.hide}
            onClick={() => fold(true)}
            className={cn(
              'z-10 mx-auto grid size-7 place-items-center rounded-full border border-line-strong bg-surface text-navy hover:border-navy',
              map ? styles.close : 'sticky top-[5.5rem]',
            )}
          >
            <PanelRightClose aria-hidden="true" className="size-4" strokeWidth={1.6} />
          </button>
        </div>
      )}
      <div id={id} className={cn('min-w-0', map && open && styles.mapPane, !open && 'lg:hidden')}>
        {(!map || open) && side}
      </div>
      {!open && (
        <div className="max-lg:hidden">
          <button
            type="button"
            ref={toggle}
            aria-expanded={false}
            aria-controls={id}
            onClick={() => fold(false)}
            className="sticky top-[5.5rem] flex w-full flex-col items-center gap-1.5 rounded-md border border-line bg-surface px-1 py-3.5 text-center text-xs font-medium text-navy shadow-rest hover:border-navy"
          >
            <PanelRightOpen aria-hidden="true" className="size-5" strokeWidth={1.6} />
            {text.show}
          </button>
        </div>
      )}
    </div>
  );
}
