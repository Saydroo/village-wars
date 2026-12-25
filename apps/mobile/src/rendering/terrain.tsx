import React, { useContext, useMemo } from 'react';
import { FilterMode, Fill, ImageShader, MipmapMode, Picture, Shader, Skia, createPicture, type SkImage, type SkPicture, type SkRSXform, type SkRect } from '@shopify/react-native-skia';
import { useDerivedValue } from 'react-native-reanimated';
import { batched } from './uiValues';
import { VillageAnimContext } from './villageAnim';
import { preloadImages, useImages } from './imageCache';
import { compile } from './shaders';
import { GROUND_PALETTES, groundColors, groundSource } from './groundShader';
import { GROUND_LAYOUTS, GROUND_MAP, GROUND_TILE, type GroundLayout } from './groundLayout';
import type { MapSeason } from '@village-wars/shared';

/**
 * BODEN von Dorf und Kampf: eine Insel im Meer, im selben Anime-Look wie die Gebäude.
 *
 * Zwei Zeichenschritte, unabhängig von der Dorfgröße:
 *  1. Wiese und Meer: EIN Shader über die ganze Fläche (groundShader.ts), Form und
 *     Flecken aus der Landkarte.
 *  2. Klippe, Steg, Wald, Felsen, Blumen: Blender-Bilder aus EINEM Sammelbild in
 *     einem Rutsch (groundLayout.ts, ~800 Teile).
 * Je Jahreszeit ein eigenes Sammelbild und eigene Farben auf derselben Insel; geladen
 * wird nur das Sammelbild der laufenden Jahreszeit.
 * Neu erzeugen: design/blender/_scripts/boden_anime.py → boden_export.py.
 */
interface Props {
  variant: 'grass' | 'battle';
  season: MapSeason;
  /** Boden-Tönung eines aktiven Dorf-Theme-Skins (z. B. Frostlande). Rein kosmetisch. */
  tint?: string;
}

const BASE: readonly number[] = [require('../assets/terrain/meadow/karte_v02.png'), require('../assets/terrain/meadow/gras_v02.png')];
/** Fest je Jahreszeit (stabile Listen, damit useImages nicht neu lädt): Landkarte, Graskachel, Sammelbild. */
const SOURCES: Record<MapSeason, readonly number[]> = {
  spring: [...BASE, require('../assets/terrain/meadow/atlas_spring_v02.png')],
  summer: [...BASE, require('../assets/terrain/meadow/atlas_summer_v02.png')],
  autumn: [...BASE, require('../assets/terrain/meadow/atlas_autumn_v02.png')],
  winter: [...BASE, require('../assets/terrain/meadow/atlas_winter_v02.png')],
};
/** Sobald die Jahreszeit feststeht (Spielwerte geladen): der Boden steht dann, bevor das Dorf erscheint. */
export function preloadGround(season: MapSeason): void {
  void preloadImages(SOURCES[season]);
}

const effect = compile(groundSource(GROUND_MAP, GROUND_TILE));
const LINEAR = { filter: FilterMode.Linear, mipmap: MipmapMode.None };
/** Herausgezoomt liegen die Bildpunkte dichter als der Bildschirm → Mipmaps gegen Flimmern beim Ziehen. */
const MIPPED = { filter: FilterMode.Linear, mipmap: MipmapMode.Linear };

/** Alle Einzelbilder des Bodens als eine Aufnahme; ein Theme-Skin färbt sie zur Hälfte um. */
function recordDecor(atlas: SkImage, { sprites, items }: GroundLayout, tint?: string): SkPicture {
  const srcs: SkRect[] = [];
  const dsts: SkRSXform[] = [];
  for (let i = 0; i < items.length; i += 4) {
    const [x, y, w, h] = sprites[items[i]!]!;
    srcs.push(Skia.XYWHRect(x, y, w, h));
    dsts.push(Skia.RSXform(items[i + 3]!, 0, items[i + 1]!, items[i + 2]!));
  }
  const paint = Skia.Paint();
  if (tint) {
    const keep = 0.45;
    const lum = [0.3, 0.55, 0.15];
    const rows = [...Skia.Color(tint)].slice(0, 3).flatMap((t, r) => [
      ...lum.map((l, c) => (r === c ? keep : 0) + (1 - keep) * l * t * 1.5),
      0,
      0,
    ]);
    paint.setColorFilter(Skia.ColorFilter.MakeMatrix([...rows, 0, 0, 0, 1, 0]));
  }
  return createPicture((canvas) => canvas.drawAtlas(atlas, srcs, dsts, paint, undefined, undefined, MIPPED));
}

export function Terrain({ variant, season, tint }: Props): React.ReactElement {
  const [map, grass, atlas] = useImages(SOURCES[season]);
  const pal = GROUND_PALETTES[season][variant];
  const colors = useMemo(() => groundColors(pal, tint), [pal, tint]);
  const decor = useMemo(() => (atlas ? recordDecor(atlas, GROUND_LAYOUTS[season], tint) : null), [atlas, season, tint]);
  // Im Dorf läuft die UI-Uhr; im Kampf und bei „Effekte reduzieren" steht das Meer still.
  const clock = useContext(VillageAnimContext)?.clock;
  const moving = useDerivedValue(() => ({ ...colors, u_t: clock ? clock.value / 1000 : 0 }));
  return (
    <>
      {effect && map && grass ? (
        <Fill>
          <Shader source={effect} uniforms={clock ? batched(moving) : { ...colors, u_t: 0 }}>
            <ImageShader image={map} tx="clamp" ty="clamp" sampling={LINEAR} />
            <ImageShader image={map} tx="repeat" ty="repeat" sampling={LINEAR} />
            <ImageShader image={grass} tx="repeat" ty="repeat" sampling={MIPPED} />
          </Shader>
        </Fill>
      ) : (
        // Lädt noch oder Shader nicht verfügbar: ruhige Wiesenfläche.
        <Fill color={pal.base} />
      )}
      {decor && <Picture picture={decor} />}
    </>
  );
}
