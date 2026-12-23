/** Jahreszeit der Karte: nur Aussehen von Dorf und Kampf, keine Spielwirkung (nicht mit der Kampf-Saison verwechseln). */
export const MAP_SEASONS = ['spring', 'summer', 'autumn', 'winter'] as const;
export type MapSeason = (typeof MAP_SEASONS)[number];

/** Erster Tag jeder Jahreszeit als "MM-TT" (game-config.json `effects.map_season`). */
export type MapSeasonConfig = Record<MapSeason, string>;

/** Jahreszeit an einem Tag (Ortszeit des Geräts). Vor dem ersten Beginn im Jahr läuft noch die letzte vom Vorjahr. */
export function mapSeasonAt(starts: MapSeasonConfig, date: Date): MapSeason {
  const day = `${String(date.getMonth() + 1).padStart(2, '0')}-${String(date.getDate()).padStart(2, '0')}`;
  const sorted = [...MAP_SEASONS].sort((a, b) => (starts[a] < starts[b] ? -1 : 1));
  return sorted.filter((s) => starts[s] <= day).pop() ?? sorted[sorted.length - 1]!;
}
