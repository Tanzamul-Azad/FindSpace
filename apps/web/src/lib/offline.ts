// The standalone public/offline.html also reads this bounded, versioned format.
export const shelfKey = 'findspace:offline:1';
export const shelfChanged = 'findspace:offline-change';
export type Snapshot = { id: string; title: string; price: string; at: number };
export function currentCopies(raw: string | null, now: number): Snapshot[] {
  try {
    const values: unknown = JSON.parse(raw ?? '[]');
    if (!Array.isArray(values)) return [];
    const seen = new Set<string>();
    return values
      .flatMap((row): Snapshot[] => {
        if (
          !row ||
          typeof row.id !== 'string' ||
          !/^[a-zA-Z0-9_-]{1,48}$/.test(row.id) ||
          seen.has(row.id) ||
          typeof row.title !== 'string' ||
          typeof row.price !== 'string' ||
          !Number.isSafeInteger(row.at) ||
          row.at > now ||
          now - row.at >= 7 * 86400000
        )
          return [];
        seen.add(row.id);
        return [{ id: row.id, title: row.title, price: row.price, at: row.at }];
      })
      .slice(0, 12);
  } catch {
    return [];
  }
}

export function clearCopies() {
  try {
    localStorage.removeItem(shelfKey);
    window.dispatchEvent(new Event(shelfChanged));
  } catch {
    /* storage unavailable */
  }
}
export function pruneCopies() {
  try {
    const raw = localStorage.getItem(shelfKey);
    if (!raw) return;
    const valid = currentCopies(raw, Date.now());
    if (valid.length === 0) clearCopies();
    else if (JSON.stringify(valid) !== raw) localStorage.setItem(shelfKey, JSON.stringify(valid));
  } catch {
    /* storage unavailable */
  }
}
