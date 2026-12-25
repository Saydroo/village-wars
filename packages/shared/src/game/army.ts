import type { DungeonDifficulty, GameConfig } from '../types/gameConfig';
import { housingUsed, unitHousing } from './clans';

/**
 * Größe der Armee: Jede Einheit belegt Stellplätze (housing_space), wie viele es gibt,
 * bestimmt die Rathausstufe (town_hall_levels). Server und App rechnen damit gleich.
 */

/** Stellplätze der Armee auf dieser Rathausstufe. */
export function armyCapacity(config: GameConfig, townHallLevel: number): number {
  let capacity = 0;
  for (const l of config.town_hall_levels.upgrade_requirements) {
    if (l.level <= townHallLevel) capacity = l.army_housing;
  }
  return capacity;
}

/** Stellplätze des Trupps im Dungeon: die Grenze der Schwierigkeit, nie mehr als die Armee selbst haben darf. */
export function dungeonCapacity(config: GameConfig, difficulty: DungeonDifficulty, townHallLevel: number): number {
  return Math.min(difficulty.army_housing ?? Infinity, armyCapacity(config, townHallLevel));
}

/**
 * Prüft einen selbst zusammengestellten Trupp: nur vorhandene Einheiten, höchstens `capacity` Plätze.
 * Liefert den Trupp ohne leere Einträge oder den Grund, warum er nicht geht.
 */
export function pickSquad(
  config: GameConfig,
  ready: Record<string, number>,
  wanted: Record<string, number>,
  capacity: number,
): { squad: Record<string, number>; problem: null } | { squad: null; problem: string } {
  const squad = Object.fromEntries(Object.entries(wanted).filter(([, n]) => n > 0));
  for (const [type, n] of Object.entries(squad)) {
    if (!Number.isInteger(n) || !Object.hasOwn(ready, type) || n > ready[type]!) return { squad: null, problem: 'So viele Einheiten hast du nicht' };
  }
  const used = housingUsed(config, Object.entries(squad).map(([unit_type, quantity]) => ({ unit_type, quantity })));
  if (used > capacity) return { squad: null, problem: `Dein Trupp ist zu groß: ${used} von ${capacity} Plätzen` };
  return { squad, problem: null };
}

/**
 * Armee für Kampf oder Dungeon. Ist sie zu groß (Bestand aus der Zeit vor dem Limit), bleibt der
 * Überschuss zu Hause: erst alle Typen im gleichen Verhältnis kürzen, dann den Rest auffüllen.
 */
export function fitArmy(
  config: GameConfig,
  army: Record<string, number>,
  capacity: number,
): Record<string, number> {
  const units = Object.entries(army)
    .map(([unit_type, quantity]) => ({ unit_type, quantity, space: unitHousing(config, unit_type) }))
    .sort((a, b) => b.space - a.space);
  const used = housingUsed(config, units);
  if (used <= capacity) return army;
  const taken = units.map((u) => Math.floor((u.quantity * capacity) / used));
  let free = capacity - units.reduce((sum, u, i) => sum + taken[i]! * u.space, 0);
  const out: Record<string, number> = {};
  units.forEach((u, i) => {
    const extra = u.space > 0 ? Math.min(u.quantity - taken[i]!, Math.floor(free / u.space)) : 0;
    free -= extra * u.space;
    if (taken[i]! + extra > 0) out[u.unit_type] = taken[i]! + extra;
  });
  return out;
}
