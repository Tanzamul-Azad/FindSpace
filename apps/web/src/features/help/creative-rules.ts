import type { AdCreative } from '@findspace/contracts';

type Media = Exclude<AdCreative['kind'], 'text'>;

export function permittedFile(kind: Media, file: Pick<File, 'type' | 'size'>) {
  const video = kind === 'video';
  const format = video
    ? file.type === 'video/mp4'
    : ['image/jpeg', 'image/png'].includes(file.type);
  return format && file.size > 0 && file.size <= (video ? 15 : 3) * 1_000_000;
}

/** A rounding tolerance allows encoded sizes such as 854 × 480. */
export function validFrame(width: number, height: number, duration?: number) {
  return (
    width > 0 &&
    height > 0 &&
    Math.abs(width / height - 16 / 9) < 0.01 &&
    (duration === undefined || (duration >= 6 && duration <= 30))
  );
}

export function cleanCreative(text: string) {
  // Match the API screen without changing how Bengali joiners render in the preview.
  const visible = text.normalize('NFKC').replace(/\p{Cf}/gu, '');
  return (
    (!text || !!visible.trim()) &&
    !/@|:\/\/|www\.|[a-z0-9-]+\.[a-z]{2,}\b|(?:\p{Nd}[.\s/()\u2010-\u2015-]*){9}|[<>]/iu.test(
      visible,
    )
  );
}
