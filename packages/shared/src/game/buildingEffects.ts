import type {
  BuildingEffectConfig,
  BuildingEffectKind,
  CommonBuildingConfig,
  ExclusiveBuildingConfig,
  FactionId,
  GameConfig,
} from '../types/gameConfig';

/**
 * Wirkung der Gebäudestufen (Kaserne, Labor, Heldenhalle, Spezialgebäude der Fraktionen).
 * Alle Zahlen stehen in der GameConfig. Baustellen (Stufe 0) wirken nicht, und je Dorf
 * zählt nur das Gebäude mit der höchsten Stufe — mehrere addieren sich nicht.
 */

export interface LeveledBuilding {
  building_type: string;
  level: number;
}

/** Höchste Stufe eines Gebäudetyps im Dorf (0 = keins oder noch im Bau). */
export function highestLevel(buildings: readonly LeveledBuilding[], type: string): number {
  let max = 0;
  for (const b of buildings) if (b.building_type === type && b.level > max) max = b.level;
  return max;
}

/** Spezialgebäude einer Fraktion (null, wenn der Typ keins dieser Fraktion ist). */
export function exclusiveBuilding(
  config: GameConfig,
  faction: FactionId,
  type: string,
): ExclusiveBuildingConfig | null {
  return config.factions_exclusive_content[faction]?.exclusive_buildings.find((b) => b.id === type) ?? null;
}

/** Wert einer Wirkung auf einer Stufe: Prozent, bei `range_aura` Kacheln. */
export function effectValue(effect: BuildingEffectConfig, level: number): number {
  const steps = Math.max(1, level) - 1;
  const v =
    effect.kind === 'range_aura'
      ? effect.base_tiles + effect.per_level_tiles * steps
      : effect.base_percent + effect.per_level_percent * steps;
  return Math.round(v * 100) / 100; // 0.5 + 0.1 × 3 = 0.8 statt 0.8000000000000001
}

/** Stärkste aktive Wirkung dieser Art im Dorf in Prozent (0 = keine). */
export function villageEffectPercent(
  config: GameConfig,
  faction: FactionId,
  buildings: readonly LeveledBuilding[],
  kind: Exclude<BuildingEffectKind, 'range_aura'>,
): number {
  let best = 0;
  for (const def of config.factions_exclusive_content[faction]?.exclusive_buildings ?? []) {
    if (def.effect?.kind !== kind) continue;
    const level = highestLevel(buildings, def.id);
    if (level >= 1) best = Math.max(best, effectValue(def.effect, level));
  }
  return best;
}

/** Um so viel Prozent verkürzt eine Kaserne dieser Stufe die Ausbildung (Stufe 1 = 0). */
export function barracksTimeReduction(config: GameConfig, level: number): number {
  const def = config.buildings_common.barracks as CommonBuildingConfig | undefined;
  return (def?.train_time_reduction_per_level_percent ?? 0) * Math.max(0, level - 1);
}

/** Tausch im Handelsposten: `amount` Holz oder Stein ergibt so viel der anderen Ressource. */
export function tradeReturn(amount: number, ratePercent: number): number {
  return Math.floor((amount * ratePercent) / 100);
}

const num = (v: number): string => String(v).replace('.', ',');

/**
 * Wirkung einer Gebäudestufe als kurzer Satz für die Infokarte, oder null, wenn die
 * Stufe außer Lebenspunkten, Schaden, Lager oder Ertrag (eigene Zeilen) nichts ändert.
 */
export function buildingEffectText(
  config: GameConfig,
  faction: FactionId,
  type: string,
  level: number,
): string | null {
  if (level < 1) return null;
  if (type === 'barracks') {
    const p = barracksTimeReduction(config, level);
    return p > 0 ? `Ausbildung ${num(p)} % schneller` : 'Ausbildung in normalem Tempo';
  }
  if (type === 'research_lab') return `Forschung bis Truppenstufe ${level}`;
  if (type === 'hero_hall') return `Held bis Stufe ${level}`;
  const effect = exclusiveBuilding(config, faction, type)?.effect;
  if (!effect) return null;
  const v = num(effectValue(effect, level));
  switch (effect.kind) {
    case 'trade':
      return `100 Holz ⇄ ${v} Stein (und umgekehrt)`;
    case 'production_bonus':
      return `Holz- und Steinertrag +${v} %`;
    case 'defense_upgrade_discount':
      return `Ausbau von Türmen, Kanonen und Mauern ${v} % günstiger`;
    case 'unit_cost_discount':
      return `Alle Einheiten ${v} % günstiger`;
    case 'melee_train_time':
      return `Nahkämpfer ${v} % schneller ausgebildet`;
    case 'exclusive_train_time':
      return `Drachen-Einheiten ${v} % schneller ausgebildet`;
    case 'slow_aura':
      return `Bodeneinheiten im Umkreis von ${num(effect.radius_tiles)} Feldern ${v} % langsamer`;
    case 'range_aura':
      return `Türme und Kanonen im Umkreis von ${num(effect.radius_tiles)} Feldern: Reichweite +${v}`;
  }
}
