export interface Health {
  status: string;
  /** The running version as shown in the UI, e.g. `0.3.0+12 (1a2b3c4)`. Absent from older backends. */
  version?: string;
}

export async function fetchHealth(): Promise<Health> {
  const response = await fetch("/api/health");
  if (!response.ok) {
    throw new Error(`Backend responded with ${response.status}`);
  }
  return (await response.json()) as Health;
}
