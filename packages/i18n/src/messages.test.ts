import assert from 'node:assert/strict';
import { readFileSync, readdirSync } from 'node:fs';
import { test } from 'node:test';

const directory = new URL('../messages/', import.meta.url);

// Include array indices so missing FAQ entries and translated lists fail at the right path.
function schema(value: unknown, key = '', fields: Record<string, string[]> = {}) {
  if (typeof value === 'string') {
    assert.ok(value.trim(), key + ' is empty');
    assert.doesNotMatch(value, /renthome|bharaghor|ভাড়াঘর|ভাড়াঘর/i, key);
    fields[key] = (value.match(/\{\w+\}/g) ?? []).sort();
  } else if (value && typeof value === 'object') {
    for (const [name, child] of Object.entries(value)) {
      schema(child, key ? key + '.' + name : name, fields);
    }
  }
  return fields;
}

const bundles = new Set(
  readdirSync(directory)
    .filter((name) => /(?:^|\.)(bn|en)\.json$/.test(name))
    .map((name) => name.replace(/(bn|en)\.json$/, '')),
);

for (const prefix of bundles) {
  test((prefix || 'core') + ' messages match across languages', () => {
    const read = (language: string) =>
      schema(JSON.parse(readFileSync(new URL(prefix + language + '.json', directory), 'utf8')));
    assert.deepEqual(read('bn'), read('en'));
  });
}
