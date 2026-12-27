// RFC 5545 uses UTC instants, CRLF, and lines of at most 75 octets. Do
// not put the thread ID, a personal contact or a private address in a file.
const stamp = (time: number) =>
  new Date(time)
    .toISOString()
    .replace(/[-:]/g, '')
    .replace(/\.\d{3}Z$/, 'Z');
function fold(line: string) {
  let bytes = 0;
  let out = '';
  const encoder = new TextEncoder();
  for (const ch of line) {
    const len = encoder.encode(ch).length;
    if (bytes + len > 75) {
      out += '\r\n ';
      bytes = 1;
    }
    out += ch;
    bytes += len;
  }
  return out;
}
function escapeText(value: string) {
  return value.replace(/([\\,;])/g, '\\$1').replace(/\r\n|\r|\n/g, '\\n');
}

export function visitCalendar(at: string, message: number, now: number, title: string) {
  const when = Date.parse(at);
  if (!Number.isFinite(when) || when <= now) return null;
  const summary = escapeText(title);
  const lines = [
    'BEGIN:VCALENDAR',
    'VERSION:2.0',
    'PRODID:-//FindSpace//Visit//EN',
    'CALSCALE:GREGORIAN',
    'BEGIN:VEVENT',
    'UID:visit-' + message + '-' + stamp(when) + '@findspace.invalid',
    'DTSTAMP:' + stamp(now),
    'DTSTART:' + stamp(when),
    'DTEND:' + stamp(when + 30 * 60000),
    'SUMMARY:' + summary,
    'CLASS:PRIVATE',
    'STATUS:CONFIRMED',
  ];
  if (when - now > 3600000)
    lines.push(
      'BEGIN:VALARM',
      'TRIGGER:-PT1H',
      'ACTION:DISPLAY',
      'DESCRIPTION:' + summary,
      'END:VALARM',
    );
  lines.push('END:VEVENT', 'END:VCALENDAR', '');
  return lines.map(fold).join('\r\n');
}
