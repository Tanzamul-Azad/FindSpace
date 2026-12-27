interface DeviceHints {
  deviceMemory?: number;
  hardwareConcurrency?: number;
  connection?: { saveData?: boolean; effectiveType?: string };
}

/** Missing browser hints should preserve the full experience. */
export function preferLiteMode(device: DeviceHints): boolean {
  const { connection, deviceMemory: memory, hardwareConcurrency: cores } = device;
  if (connection?.saveData || ['slow-2g', '2g', '3g'].includes(connection?.effectiveType ?? ''))
    return true;
  if (memory && memory <= 2) return true;
  return !!cores && (cores <= 2 || (cores <= 4 && !!memory && memory <= 4));
}
