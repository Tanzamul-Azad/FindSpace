/** Use the rental market's calendar even when the browser is in another time zone. */
const dhaka = new Intl.DateTimeFormat('sv-SE', {
  timeZone: 'Asia/Dhaka',
  year: 'numeric',
  month: '2-digit',
  day: '2-digit',
});

export const todayInDhaka = (now = new Date()) => dhaka.format(now);

export function validAvailability(day: string, today = todayInDhaka()) {
  if (!/^\d{4}-\d{2}-\d{2}$/.test(day) || day < today) return false;
  const date = new Date(day);
  return Number.isFinite(date.getTime()) && date.toISOString().slice(0, 10) === day;
}
