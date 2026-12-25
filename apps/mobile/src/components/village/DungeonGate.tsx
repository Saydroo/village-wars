import React, { useMemo } from 'react';
import { gridToScreen } from '@village-wars/shared';
import { BuildingSprite } from '../../rendering/buildingSprite';
import { closedSprite, useBuildingLevelSprites } from '../../rendering/humanBuildingAssets';
import { PORTAL_SPOT } from '../../rendering/groundLayout';

/**
 * DUNGEON-TOR auf der Portalinsel vor dem Dorf (Blender: portal_anime.py, eine Stufe je
 * Rathausstufe). Es steht immer da: verschlossen mit Steinscheibe und Kette, solange der
 * Dungeon zu ist; mit Wirbel, Feuer und Runenlicht, solange er offen ist. Die Insel liegt
 * außerhalb des Baufelds, das Tor verdeckt also nie ein Gebäude und keinen Bauplatz.
 */
const TYPE = 'dungeon_portal';
const AT = gridToScreen(PORTAL_SPOT.x, PORTAL_SPOT.y);
/** Trefferfläche um den Fußpunkt (Weltpixel): Podest und Ring. */
const HIT = { side: 74, up: 168, down: 44 };

/** Liegt der Weltpunkt auf dem Tor? `slack` = Zugabe für den Finger. */
export function onDungeonGate(x: number, y: number, slack: number): boolean {
  return Math.abs(x - AT.x) <= HIT.side + slack && y >= AT.y - HIT.up - slack && y <= AT.y + HIT.down + slack;
}

export const DungeonGate = React.memo(function DungeonGate({ level, open, still }: {
  /** Rathausstufe des Dorfs. */
  level: number;
  open: boolean;
  still: boolean;
}): React.ReactElement | null {
  const looks = useMemo(() => [{ building_type: TYPE, level }], [level]);
  const sprite = useBuildingLevelSprites(looks)(TYPE, level);
  if (!sprite) return null;
  return <BuildingSprite type={TYPE} level={level} maxLevel={level} cx={AT.x} cy={AT.y} sprite={open ? sprite : closedSprite(sprite)} reduceEffects={still} />;
});
