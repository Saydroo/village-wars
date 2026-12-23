import type { GameConfig } from '../types/gameConfig';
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
