import React from 'react';
import { Circle, Group, Image as SkiaImage, vec } from '@shopify/react-native-skia';
import { BuildingFxImage } from './buildingEffects';
import type { LevelBuildingSprite } from './humanBuildingAssets';

/**
 * MAUER-RENDERER: eine 1×1-Mauer aus dem Blender-Bild ihrer Stufe.
 *
 * Welches der acht Teile (gerade, Laterne, Turm …) auf die Kachel gehört, entscheidet
 * allein `wallPiece` (shared/wallConnect.ts); hier ist reine Optik. Gerade Stücke sind
 * EIN Bild ohne Bewegung, nur Laternen und Türme haben Effekte — ein Ring aus 64 Mauern
 * bleibt so billig.
 */
export interface WallSpriteProps {
  /** Screen-Fußpunkt = gridToScreen(Footprint-Zentrum), wie bei BuildingSprite. */
  cx: number;
  cy: number;
  /** Bild des Mauerteils; null = lädt noch (Platz bleibt leer). */
  sprite: LevelBuildingSprite | null;
  selected?: boolean;
  /** Keine Bewegung („Effekte reduzieren"). */
  still?: boolean;
}

function WallSpriteImpl({ cx, cy, sprite, selected = false, still = false }: WallSpriteProps): React.ReactElement | null {
  if (!sprite) return null;
  const { image, anchor, displayWidth: w, effects } = sprite;
  const h = w * (image.height() / (image.width() || 1));
  const ix = cx - anchor[0] * w;
  const iy = cy - anchor[1] * h;
  return (
    <Group>
      {selected && (
        <Group transform={[{ scaleY: 0.5 }]} origin={vec(cx, cy)}>
          <Circle cx={cx} cy={cy} r={sprite.ringRadius} color="#ffffff" style="stroke" strokeWidth={3} opacity={0.9} />
        </Group>
      )}
      {effects ? (
        <BuildingFxImage fx={effects} frame={{ ix, iy, w, h }} image={image} still={still} />
      ) : (
        <SkiaImage image={image} x={ix} y={iy} width={w} height={h} fit="contain" />
      )}
    </Group>
  );
}

/** React.memo: `sprite` ist referenzstabil, unveränderte Mauern werden beim Dorf-Render übersprungen. */
export const WallSprite = React.memo(WallSpriteImpl);
