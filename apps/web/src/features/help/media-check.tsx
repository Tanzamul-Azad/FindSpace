'use client';
import { useEffect, useRef, useState } from 'react';
import type { Dictionary } from '@/i18n/dictionary';
import { permittedFile, validFrame } from './creative-rules';

type Status = 'pending' | 'bad' | 'ready' | 'empty';

export function MediaCheck({
  kind,
  t,
  describe,
  report,
  seconds,
}: {
  kind: 'image' | 'video';
  t: Dictionary['advertise'];
  describe: string;
  report: (status: Status) => void;
  seconds: (n: number) => void;
}) {
  const input = useRef<HTMLInputElement>(null);
  const [source, setSource] = useState<string>();
  const [status, setStatus] = useState<Status>('empty');
  useEffect(
    () => () => {
      if (source) URL.revokeObjectURL(source);
    },
    [source],
  );
  const update = (next: Status) => {
    setStatus(next);
    report(next);
  };
  const choose = (file?: File) => {
    if (!file) {
      setSource(undefined);
      update('empty');
      return;
    }
    if (!permittedFile(kind, file)) {
      setSource(undefined);
      update('bad');
      return;
    }
    try {
      setSource(URL.createObjectURL(file));
      update('pending');
    } catch {
      update('bad');
    }
  };
  return (
    <div className="grid min-w-0 gap-2 text-sm">
      <label className="block font-medium">
        {t.localCheck}
        <input
          type="file"
          className="mt-1 block min-h-11 w-full min-w-0 text-sm file:me-2 file:min-h-11 file:rounded-sm file:bg-tint-sky file:px-3 file:text-navy"
          ref={input}
          accept={kind === 'image' ? 'image/jpeg,image/png' : 'video/mp4'}
          onChange={(e) => choose(e.currentTarget.files?.[0])}
        />
      </label>
      <p className="text-muted">{t.localHint}</p>
      {source &&
        status !== 'bad' &&
        (kind === 'image' ? (
          // The browser owns this temporary blob. It must never pass through the image optimiser.
          // eslint-disable-next-line @next/next/no-img-element
          <img
            key={source}
            src={source}
            alt={describe}
            className="aspect-video w-full rounded-sm object-contain"
            onError={() => update('bad')}
            onLoad={(e) => {
              const im = e.currentTarget;
              update(validFrame(im.naturalWidth, im.naturalHeight) ? 'ready' : 'bad');
            }}
          />
        ) : (
          <video
            key={source}
            src={source}
            controls
            muted
            playsInline
            preload="metadata"
            className="aspect-video w-full rounded-sm bg-midnight"
            aria-label={describe || t.video}
            onError={() => update('bad')}
            onLoadedMetadata={(e) => {
              const v = e.currentTarget;
              if (validFrame(v.videoWidth, v.videoHeight, v.duration)) {
                seconds(Math.ceil(v.duration));
                update('ready');
              } else update('bad');
            }}
          />
        ))}
      {status === 'ready' && (
        <p role="status" className="text-fresh-ink">
          {t.goodFile}
        </p>
      )}
      {status === 'bad' && (
        <p role="alert" className="text-accent">
          {t.badFile}
        </p>
      )}
      {status !== 'empty' && (
        <button
          type="button"
          className="min-h-11 justify-self-start font-medium text-navy underline"
          onClick={() => {
            if (input.current) input.current.value = '';
            choose();
            input.current?.focus();
          }}
        >
          {t.clear}
        </button>
      )}
    </div>
  );
}
