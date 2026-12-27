import { it, expect } from 'vitest';
import { visitCalendar } from './calendar';

const at = '2027-01-01T09:00:00+06:00';
const now = Date.parse(at) - 2 * 3600000;
it('exports the scheduled Dhaka time as a private half-hour event and a single reminder', () => {
  const ics = visitCalendar(at, 5, now, 'FindSpace')!;
  expect(ics).toContain('DTSTART:20270101T030000Z\r\nDTEND:20270101T033000Z');
  expect(ics).toContain('TRIGGER:-PT1H');
  expect(ics).toContain('CLASS:PRIVATE');
  expect(ics.endsWith('END:VCALENDAR\r\n')).toBe(true);
  expect(visitCalendar(at, 5, now + 3600000, 'FindSpace')).not.toContain('VALARM');
  expect(visitCalendar(at, 5, Date.parse(at), 'x')).toBeNull();
  expect(visitCalendar('bad', 5, now, 'x')).toBeNull();
});
it('folds Unicode by byte, escapes separators and keeps event identity stable', () => {
  const title = 'বাসা দেখতে যাব '.repeat(8) + ',;\r\nLOCATION:test';
  const data = visitCalendar(at, 5, now, title)!;
  expect(data.split('\r\n').every((line) => new TextEncoder().encode(line).length <= 75)).toBe(
    true,
  );
  expect(data.replaceAll('\r\n ', '')).toContain(
    'বাসা দেখতে যাব '.repeat(8) + '\\,\\;\\nLOCATION:test',
  );
  expect(data.match(/UID:.*/)?.[0]).toBe(
    visitCalendar(at, 5, now + 1, 'English')?.match(/UID:.*/)?.[0],
  );
});
