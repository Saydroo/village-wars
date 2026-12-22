import { useEffect, useMemo, useState } from 'react';
import { Skia, loadData, useImage, type SkImage } from '@shopify/react-native-skia';
import type { ContentBox } from './spriteContentBox';

/**
 * Lädt die MENSCHEN-Gebäude-Sprites (Blender-Renders, 512er-Master mit
 * Fußpunkt-Anker) als Skia-Bilder — analog zum Einheiten-Weg
 * (humanUnitAssets.ts) und INKLUSIVE Anker aus der manifest.json.
 * Fehlt für einen Typ ein Sprite, rendert der Renderer weiter die
 * prozedurale Vektor-Optik.
 *
 * RN `require()` braucht statische String-Literale → die real vorhandenen
 * Gebäude-PNGs stehen in BUILDING_SOURCES; der Anker kommt generisch aus dem
 * Manifest. Neues Gebäude = EINE Zeile in BUILDING_SOURCES + eine useImage-
 * Zeile unten. useImage MUSS unkonditional laufen (feste Hook-Anzahl).
 *
 * Die Anzeigegröße kommt NICHT von hier, sondern aus dem gemeinsamen
 * Weltmaßstab (`buildingDisplayWidth`, packages/shared → worldScale.ts).
 */

const manifest = require('../assets/factions/humans/manifest.json') as {
  buildings?: Record<string, { file: string; anchor?: number[] }>;
  building_levels?: Record<
    string,
    Record<string, { file: string; anchor?: number[]; display_width?: number; content_box?: number[] }>
  >;
};

export interface BuildingSprite {
  image: SkImage | null;
  /** Verankerungspunkt [x,y] in 0..1 der Master-Leinwand (Fußpunkt = Kachelmitte). */
  anchor: [number, number];
}

function anchorOf(type: string): [number, number] {
  const a = manifest.buildings?.[type]?.anchor;
  return Array.isArray(a) && a.length === 2 ? [a[0]!, a[1]!] : [0.5, 1.0];
}

export function useHumanBuildingSprites(): Record<string, BuildingSprite> {
  const town_hall = useImage(require('../assets/factions/humans/buildings/town_hall.png'));
  const clan_castle = useImage(require('../assets/factions/humans/buildings/clan_castle.png'));
  const barracks = useImage(require('../assets/factions/humans/buildings/barracks.png'));
  const watchtower = useImage(require('../assets/factions/humans/buildings/watchtower.png'));
  const cannon = useImage(require('../assets/factions/humans/buildings/cannon.png'));
  const wall = useImage(require('../assets/factions/humans/buildings/wall.png'));
  const gold_mine = useImage(require('../assets/factions/humans/buildings/gold_mine.png'));
  const quarry = useImage(require('../assets/factions/humans/buildings/quarry.png'));
  const lumber_camp = useImage(require('../assets/factions/humans/buildings/lumber_camp.png'));
  const storage_gold = useImage(require('../assets/factions/humans/buildings/storage_gold.png'));
  const storage_stone = useImage(require('../assets/factions/humans/buildings/storage_stone.png'));
  const storage_wood = useImage(require('../assets/factions/humans/buildings/storage_wood.png'));
  const research_lab = useImage(require('../assets/factions/humans/buildings/research_lab.png'));
  const hero_hall = useImage(require('../assets/factions/humans/buildings/hero_hall.png'));
  // Referenzstabil je Bild-Set (useMemo): ein neues Objekt entsteht NUR, wenn ein
  // Sprite fertig dekodiert (SkImage-Ref wechselt). So bleiben Objekt UND Anker-
  // Arrays über die vielen Frames konstant → React.memo(BuildingSprite) kann
  // unveränderte Gebäude überspringen (sonst wäre der Anker jeden Frame neu).
  return useMemo(
    () => ({
      town_hall: { image: town_hall, anchor: anchorOf('town_hall') },
      clan_castle: { image: clan_castle, anchor: anchorOf('clan_castle') },
      barracks: { image: barracks, anchor: anchorOf('barracks') },
      watchtower: { image: watchtower, anchor: anchorOf('watchtower') },
      cannon: { image: cannon, anchor: anchorOf('cannon') },
      wall: { image: wall, anchor: anchorOf('wall') },
      gold_mine: { image: gold_mine, anchor: anchorOf('gold_mine') },
      quarry: { image: quarry, anchor: anchorOf('quarry') },
      lumber_camp: { image: lumber_camp, anchor: anchorOf('lumber_camp') },
      storage_gold: { image: storage_gold, anchor: anchorOf('storage_gold') },
      storage_stone: { image: storage_stone, anchor: anchorOf('storage_stone') },
      storage_wood: { image: storage_wood, anchor: anchorOf('storage_wood') },
      research_lab: { image: research_lab, anchor: anchorOf('research_lab') },
      hero_hall: { image: hero_hall, anchor: anchorOf('hero_hall') },
    }),
    [town_hall, clan_castle, barracks, watchtower, cannon, wall, gold_mine, quarry, lumber_camp, storage_gold, storage_stone, storage_wood, research_lab, hero_hall],
  );
}

// ---------------------------------------------------------------------------
// PRO-LEVEL-SPRITES (Anime-Gebäude, zuerst das Rathaus mit 10 Stufen)
// ---------------------------------------------------------------------------
// Welches Bild zu welchem Level gehört, steht im Manifest (`building_levels`),
// nicht im Code. Hier stehen nur die statischen require()-Zeilen, weil Metro
// String-Literale braucht. Geladen wird je Gebäude NUR das Bild des aktuellen
// Levels (useBuildingLevelSprite), nicht alle zehn.

const LEVEL_SOURCES: Record<string, number> = {
  'town_hall_anime_l01_v01.png': require('../assets/factions/humans/buildings/town_hall_anime_l01_v01.png'),
  'town_hall_anime_l02_v01.png': require('../assets/factions/humans/buildings/town_hall_anime_l02_v01.png'),
  'town_hall_anime_l03_v01.png': require('../assets/factions/humans/buildings/town_hall_anime_l03_v01.png'),
  'town_hall_anime_l04_v01.png': require('../assets/factions/humans/buildings/town_hall_anime_l04_v01.png'),
  'town_hall_anime_l05_v02.png': require('../assets/factions/humans/buildings/town_hall_anime_l05_v02.png'),
  'town_hall_anime_l06_v01.png': require('../assets/factions/humans/buildings/town_hall_anime_l06_v01.png'),
  'town_hall_anime_l07_v01.png': require('../assets/factions/humans/buildings/town_hall_anime_l07_v01.png'),
  'town_hall_anime_l08_v01.png': require('../assets/factions/humans/buildings/town_hall_anime_l08_v01.png'),
  'town_hall_anime_l09_v01.png': require('../assets/factions/humans/buildings/town_hall_anime_l09_v01.png'),
  'town_hall_anime_l10_v01.png': require('../assets/factions/humans/buildings/town_hall_anime_l10_v01.png'),
};

interface LevelEntry {
  file: string;
  anchor: [number, number];
  displayWidth: number;
  contentBox: ContentBox;
}

/** Ein geladenes Level-Sprite: Bild + seine eigene Platzierung. */
export interface LevelBuildingSprite {
  image: SkImage;
  /** Anker in 0..1 der Leinwand = Grundrissmitte (der Renderer ankert auf footprintCenter). */
  anchor: [number, number];
  /** Anzeigebreite in Weltpixeln bei Zoom 1 — ersetzt buildingDisplayWidth × Typ-Faktor. */
  displayWidth: number;
  /** Opake Bildfläche [l, t, r, b] in 0..1 (Kamera-Klemmung, Culling). */
  contentBox: ContentBox;
}

/** Manifest einmal lesen; Einträge ohne passende require()-Zeile fallen weg (→ Fallback). */
const LEVEL_TABLE: Map<string, Map<number, LevelEntry>> = (() => {
  const out = new Map<string, Map<number, LevelEntry>>();
  for (const [type, levels] of Object.entries(manifest.building_levels ?? {})) {
    const byLevel = new Map<number, LevelEntry>();
    for (const [lv, e] of Object.entries(levels)) {
      const a = e.anchor;
      const cb = e.content_box;
      if (
        LEVEL_SOURCES[e.file] === undefined ||
        !Array.isArray(a) || a.length !== 2 ||
        !Array.isArray(cb) || cb.length !== 4 ||
        typeof e.display_width !== 'number'
      ) continue;
      byLevel.set(Number(lv), {
        file: e.file,
        anchor: [a[0]!, a[1]!],
        displayWidth: e.display_width,
        contentBox: [cb[0]!, cb[1]!, cb[2]!, cb[3]!],
      });
    }
    if (byLevel.size > 0) out.set(type, byLevel);
  }
  return out;
})();

/** Bereits dekodierte Level-Bilder (pro Datei einmal, nur die tatsächlich gebrauchten). */
const levelImageCache = new Map<string, SkImage>();
const imgFactory = Skia.Image.MakeImageFromEncoded.bind(Skia.Image);

function toSprite(entry: LevelEntry, image: SkImage): LevelBuildingSprite {
  return { image, anchor: entry.anchor, displayWidth: entry.displayWidth, contentBox: entry.contentBox };
}

/**
 * Sprite eines Gebäudes für GENAU ein Level. Lädt nur dieses eine Bild.
 * Liefert null, solange es dafür keinen Manifest-Eintrag gibt (→ der Aufrufer
 * nimmt das alte Einzelbild als Fallback). Beim Levelwechsel bleibt das alte
 * Bild MIT seiner alten Platzierung stehen, bis das neue dekodiert ist — so
 * springt beim Upgrade von Stufe 5 (512er) auf 6 (768er) nichts.
 */
export function useBuildingLevelSprite(type: string, level: number | undefined): LevelBuildingSprite | null {
  const entry = level === undefined ? undefined : LEVEL_TABLE.get(type)?.get(level);
  const [loaded, setLoaded] = useState<LevelBuildingSprite | null>(() => {
    const hit = entry ? levelImageCache.get(entry.file) : undefined;
    return entry && hit ? toSprite(entry, hit) : null;
  });
  useEffect(() => {
    if (!entry) return;
    const hit = levelImageCache.get(entry.file);
    if (hit) {
      setLoaded((cur) => (cur?.image === hit ? cur : toSprite(entry, hit)));
      return;
    }
    let alive = true;
    loadData<SkImage>(LEVEL_SOURCES[entry.file], imgFactory).then((img) => {
      if (!img) return;
      levelImageCache.set(entry.file, img);
      if (alive) setLoaded(toSprite(entry, img));
    });
    return () => {
      alive = false;
    };
  }, [entry]);
  return entry ? loaded : null;
}
