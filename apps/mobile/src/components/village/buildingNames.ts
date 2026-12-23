import type { FactionId, GameConfig } from '@village-wars/shared';

/** Anzeigename eines Gebaeudetyps (gemeinsam oder fraktionsexklusiv). */
export function buildingName(config: GameConfig, type: string, faction: FactionId): string {
  const common = config.buildings_common[type];
  if (common && typeof common === 'object' && common.display_name) return common.display_name;
  return config.factions_exclusive_content[faction]?.exclusive_buildings.find((b) => b.id === type)?.display_name ?? type;
}
