const hour = 3600000;
type Exposure = { id: string; at: number };

/** Per browser, without an advertising identifier, audience profile or remote tracking. */
export function reserveExposure(
  ids: string[],
  now: number,
  storage: Pick<Storage, 'getItem' | 'setItem'>,
) {
  const key = 'findspace:sponsored:v1';
  const stored: unknown = JSON.parse(storage.getItem(key) ?? '[]');
  if (!Array.isArray(stored)) return;
  const recent = stored.filter(
    (v): v is Exposure =>
      v &&
      typeof v.id === 'string' &&
      Number.isFinite(v.at) &&
      v.at > now - 24 * hour &&
      v.at <= now,
  );
  // Retain all active caps. Evicting a live entry allows it to repeat too soon.
  if (recent.length >= 100) return;
  const id = ids.find((candidate) => {
    const seen = recent.filter((v) => v.id === candidate);
    return seen.length < 3 && !seen.some((v) => v.at > now - 2 * hour);
  });
  if (!id) return;
  storage.setItem(key, JSON.stringify([...recent, { id, at: now }]));
  return id;
}
