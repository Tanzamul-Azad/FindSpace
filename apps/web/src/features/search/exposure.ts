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
  const id = ids.find((candidate) => {
    const seen = recent.filter((v) => v.id === candidate);
    return seen.length < 3 && !seen.some((v) => v.at > now - 2 * hour);
  });
  if (!id) return;
  storage.setItem(key, JSON.stringify([...recent.slice(-99), { id, at: now }]));
  return id;
}
