import { describe, expect, it } from 'vitest';
import { preferLiteMode } from './lite-mode';

describe('optional media budget', () => {
  it.each(['slow-2g', '2g', '3g'])('defers media on %s', (effectiveType) => {
    expect(preferLiteMode({ connection: { effectiveType } })).toBe(true);
  });

  it('honours data saver even with a fast radio', () => {
    expect(preferLiteMode({ connection: { effectiveType: '4g', saveData: true } })).toBe(true);
  });

  it('limits graphics on constrained devices', () => {
    expect(preferLiteMode({ hardwareConcurrency: 2 })).toBe(true);
    expect(preferLiteMode({ deviceMemory: 2 })).toBe(true);
    expect(preferLiteMode({ deviceMemory: 4, hardwareConcurrency: 4 })).toBe(true);
  });

  it('preserves full media without hints and on capable hardware', () => {
    expect(preferLiteMode({})).toBe(false);
    expect(preferLiteMode({ hardwareConcurrency: 4, deviceMemory: 8 })).toBe(false);
  });
});
