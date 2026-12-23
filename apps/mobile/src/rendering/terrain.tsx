import React, { useContext, useMemo } from 'react';
import { FilterMode, Fill, ImageShader, MipmapMode, Picture, Shader, Skia, createPicture, type SkImage, type SkPicture, type SkRSXform, type SkRect } from '@shopify/react-native-skia';
import { useDerivedValue } from 'react-native-reanimated';
import { batched } from './uiValues';
import { VillageAnimContext } from './villageAnim';
import { preloadImages, useImages } from './imageCache';
import { compile } from './shaders';
import { GROUND_PALETTES, groundColors, groundSource } from './groundShader';
import { GROUND_ITEMS, GROUND_MAP, GROUND_SPRITES, GROUND_TILE } from './groundLayout';

/**
 * BODEN von Dorf und Kampf: eine Insel im Meer, im selben Anime-Look wie die Gebäude.
 *
 * Zwei Zeichenschritte, unabhängig von der Dorfgröße:
 *  1. Wiese und Meer: EIN Shader über die ganze Fläche (groundShader.ts), Form und
 *     Flecken aus der Landkarte.
 *  2. Klippe, Steg, Wald, Felsen, Blumen: Blender-Bilder aus EINEM Sammelbild in
 *     einem Rutsch (groundLayout.ts, ~780 Teile).
 * Neu erzeugen: design/blender/_scripts/boden_anime.py → boden_export.py.
 */
interface Props {
  variant: 'grass' | 'battle';
  /** Boden-Tönung eines aktiven Dorf-Theme-Skins (z. B. Frostlande). Rein kosmetisch. */
  tint?: string;
}

const SOURCES: readonly number[] = [
  require('../assets/terrain/meadow/karte_v01.png'),
  require('../assets/terrain/meadow/gras_v01.png'),
  require('../assets/terrain/meadow/atlas_v01.png'),
];
// Schon beim App-Start laden: der Boden steht dann, bevor das Dorf erscheint.
void preloadImages(SOURCES);

const effect = compile(groundSource(GROUND_MAP, GROUND_TILE));
const LINEAR = { filter: FilterMode.Linear, mipmap: MipmapMode.None };
/** Herausgezoomt liegen die Bildpunkte dichter als der Bildschirm → Mipmaps gegen Flimmern beim Ziehen. */
const MIPPED = { filter: FilterMode.Linear, mipmap: MipmapMode.Linear };

/** Alle Einzelbilder des Bodens als eine Aufnahme; ein Theme-Skin färbt sie zur Hälfte um. */
function recordDecor(atlas: SkImage, tint?: string): SkPicture {
  const srcs: SkRect[] = [];
  const dsts: SkRSXform[] = [];
  for (let i = 0; i < GROUND_ITEMS.length; i += 4) {
    const [x, y, w, h] = GROUND_SPRITES[GROUND_ITEMS[i]!]!;
    srcs.push(Skia.XYWHRect(x, y, w, h));
    dsts.push(Skia.RSXform(GROUND_ITEMS[i + 3]!, 0, GROUND_ITEMS[i + 1]!, GROUND_ITEMS[i + 2]!));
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

export function Terrain({ variant, tint }: Props): React.ReactElement {
  const [map, grass, atlas] = useImages(SOURCES);
  const pal = GROUND_PALETTES[variant];
  const colors = useMemo(() => groundColors(pal, tint), [pal, tint]);
  const decor = useMemo(() => (atlas ? recordDecor(atlas, tint) : null), [atlas, tint]);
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
