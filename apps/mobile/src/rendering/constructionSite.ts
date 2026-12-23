import { footprintTiles, type Building } from '@village-wars/shared';

/**
 * BAUSTELLE: Ein neues Gebäude steht bis zum Ende der Bauzeit auf Stufe 0. Dafür gibt es
 * je Grundfläche (2×2, 3×3) ein Bild pro Bauabschnitt, im Manifest als Typ `site_2` /
 * `site_3` mit den „Stufen" 1–3: Baugrube, Rohbau, Dachstuhl (baustelle_anime.py).
 */
export const SITE_PREFIX = 'site_';
const PHASES = 3;

/** Bauabschnitt 1–3 nach verstrichener Bauzeit. */
export function sitePhase(startedAt: string | null, finishAt: string | null, now: number): number {
  const t0 = startedAt ? Date.parse(startedAt) : NaN;
  const t1 = finishAt ? Date.parse(finishAt) : NaN;
  if (!(t1 > t0)) return 1;
  return Math.min(PHASES, Math.max(1, 1 + Math.floor((PHASES * (now - t0)) / (t1 - t0))));
}

/** Welches Bild ein Gebäude im Bau zeigt; null = fertig oder keine Baustelle in dieser Größe. */
export function siteLook(b: Building, now: number): { building_type: string; level: number } | null {
  const [w] = footprintTiles(b.building_type);
  if (b.level > 0 || w < 2 || w > 3) return null;
  return { building_type: `${SITE_PREFIX}${w}`, level: sitePhase(b.upgrade_started_at, b.upgrade_finish_at, now) };
}
