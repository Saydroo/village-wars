import { useEffect, useMemo, useState } from 'react';
import { Skia, loadData, useImage, type SkImage } from '@shopify/react-native-skia';
import type { ContentBox } from './spriteContentBox';
import type { BuildingEffects, EffectLayer, EffectOrbit, EffectParts, EffectSpot, EffectWarp, Vec2 } from './buildingEffects';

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
  /** Bewegte Teile der flachen Einzelbilder (Fahnen, Fackeln, Glanz). */
  building_effects?: Record<string, ManifestEffects>;
  building_levels?: Record<
    string,
    Record<string, { file: string; anchor?: number[]; display_width?: number; content_box?: number[]; effects?: ManifestEffects }>
  >;
};

/** Effekt-Daten eines Levels, wie town_hall_export.py sie ins Manifest schreibt. */
interface ManifestEffects {
  layers?: {
    file: string; box?: number[]; z?: string; move?: number[]; period?: number; phase?: number;
    spin?: number; swing?: number; ring?: number; pivot?: number[]; cloth?: string; amp?: number;
    kind?: string; windows?: number[][]; warm?: boolean;
  }[];
  glows?: { at?: number[]; r?: number; color?: string }[];
  smoke?: number[][];
  lightning?: { every?: number; color?: string; bolts?: { a?: number[]; b?: number[]; layer?: number }[] };
  clocks?: { c?: number[]; u?: number[]; v?: number[] }[];
  twinkles?: { at?: number[]; r?: number; color?: string }[];
  orbits?: {
    c?: number[]; u?: number[]; v?: number[]; du?: number; dv?: number; n?: number; period?: number; r?: number;
    color?: string; kind?: string;
  }[];
  parts?: { at?: number[]; w?: number; h?: number; n?: number; period?: number; kind?: string; color?: string }[];
  arcs?: { at?: number[]; r?: number; color?: string }[];
  warps?: { box?: number[]; cloth?: string; amp?: number; flip?: boolean }[];
}

export interface BuildingSprite {
  image: SkImage | null;
  /** Verankerungspunkt [x,y] in 0..1 der Master-Leinwand (Fußpunkt = Kachelmitte). */
  anchor: [number, number];
  /** Bewegte Teile des Einzelbilds (Fahnen, Fackeln, Glanz); null = keine. */
  effects: BuildingEffects | null;
}

function anchorOf(type: string): [number, number] {
  const a = manifest.buildings?.[type]?.anchor;
  return Array.isArray(a) && a.length === 2 ? [a[0]!, a[1]!] : [0.5, 1.0];
}

/** Einmal gelesen → referenzstabil. Kaputte Einträge fallen weg (Gebäude ohne Bewegung). */
let baseEffects: Record<string, BuildingEffects> | null = null;
function baseEffectsTable(): Record<string, BuildingEffects> {
  if (baseEffects) return baseEffects;
  baseEffects = {};
  for (const [type, fx] of Object.entries(manifest.building_effects ?? {})) {
    const e = parseEffects(fx);
    // Einzelbilder haben keine eigenen Ebenen-Bilder; Einträge mit Ebenen wären ein Fehler.
    if (e && e.layers.length === 0) baseEffects[type] = { ...e, layers: [] };
  }
  return baseEffects;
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
  const fx = baseEffectsTable();
  return useMemo(
    () => ({
      town_hall: { image: town_hall, anchor: anchorOf('town_hall'), effects: fx['town_hall'] ?? null },
      clan_castle: { image: clan_castle, anchor: anchorOf('clan_castle'), effects: fx['clan_castle'] ?? null },
      barracks: { image: barracks, anchor: anchorOf('barracks'), effects: fx['barracks'] ?? null },
      watchtower: { image: watchtower, anchor: anchorOf('watchtower'), effects: fx['watchtower'] ?? null },
      cannon: { image: cannon, anchor: anchorOf('cannon'), effects: fx['cannon'] ?? null },
      wall: { image: wall, anchor: anchorOf('wall'), effects: fx['wall'] ?? null },
      gold_mine: { image: gold_mine, anchor: anchorOf('gold_mine'), effects: fx['gold_mine'] ?? null },
      quarry: { image: quarry, anchor: anchorOf('quarry'), effects: fx['quarry'] ?? null },
      lumber_camp: { image: lumber_camp, anchor: anchorOf('lumber_camp'), effects: fx['lumber_camp'] ?? null },
      storage_gold: { image: storage_gold, anchor: anchorOf('storage_gold'), effects: fx['storage_gold'] ?? null },
      storage_stone: { image: storage_stone, anchor: anchorOf('storage_stone'), effects: fx['storage_stone'] ?? null },
      storage_wood: { image: storage_wood, anchor: anchorOf('storage_wood'), effects: fx['storage_wood'] ?? null },
      research_lab: { image: research_lab, anchor: anchorOf('research_lab'), effects: fx['research_lab'] ?? null },
      hero_hall: { image: hero_hall, anchor: anchorOf('hero_hall'), effects: fx['hero_hall'] ?? null },
    }),
    [town_hall, clan_castle, barracks, watchtower, cannon, wall, gold_mine, quarry, lumber_camp, storage_gold, storage_stone, storage_wood, research_lab, hero_hall, fx],
  );
}

// ---------------------------------------------------------------------------
// PRO-LEVEL-SPRITES (Anime-Gebäude, zuerst das Rathaus mit 10 Stufen)
// ---------------------------------------------------------------------------
// Welches Bild zu welchem Level gehört, steht im Manifest (`building_levels`),
// nicht im Code. Hier stehen nur die statischen require()-Zeilen, weil Metro
// String-Literale braucht. Geladen wird je Gebäude NUR das Bild des aktuellen
// Levels (useBuildingLevelSprite), nicht alle zehn.
// Quelle der Rathaus-Bilder: design/blender/_scripts/town_hall_anime.py.

const LEVEL_SOURCES: Record<string, number> = {
  'town_hall_l01_fx_busch0_v03.png': require('../assets/factions/humans/buildings/town_hall_l01_fx_busch0_v03.png'),
  'town_hall_l01_fx_busch1_v03.png': require('../assets/factions/humans/buildings/town_hall_l01_fx_busch1_v03.png'),
  'town_hall_l01_fx_fahne_tuch_v03.png': require('../assets/factions/humans/buildings/town_hall_l01_fx_fahne_tuch_v03.png'),
  'town_hall_l01_fx_glocke_x_v03.png': require('../assets/factions/humans/buildings/town_hall_l01_fx_glocke_x_v03.png'),
  'town_hall_l01_fx_glocke_y_v03.png': require('../assets/factions/humans/buildings/town_hall_l01_fx_glocke_y_v03.png'),
  'town_hall_l01_fx_licht_a_v03.png': require('../assets/factions/humans/buildings/town_hall_l01_fx_licht_a_v03.png'),
  'town_hall_l01_fx_licht_b_v03.png': require('../assets/factions/humans/buildings/town_hall_l01_fx_licht_b_v03.png'),
  'town_hall_l01_v03.png': require('../assets/factions/humans/buildings/town_hall_l01_v03.png'),
  'town_hall_l02_fx_busch0_v03.png': require('../assets/factions/humans/buildings/town_hall_l02_fx_busch0_v03.png'),
  'town_hall_l02_fx_busch1_v03.png': require('../assets/factions/humans/buildings/town_hall_l02_fx_busch1_v03.png'),
  'town_hall_l02_fx_fahne_tuch_v03.png': require('../assets/factions/humans/buildings/town_hall_l02_fx_fahne_tuch_v03.png'),
  'town_hall_l02_fx_licht_a_v03.png': require('../assets/factions/humans/buildings/town_hall_l02_fx_licht_a_v03.png'),
  'town_hall_l02_fx_licht_b_v03.png': require('../assets/factions/humans/buildings/town_hall_l02_fx_licht_b_v03.png'),
  'town_hall_l02_v03.png': require('../assets/factions/humans/buildings/town_hall_l02_v03.png'),
  'town_hall_l03_fx_ban3_v03.png': require('../assets/factions/humans/buildings/town_hall_l03_fx_ban3_v03.png'),
  'town_hall_l03_fx_busch0_v03.png': require('../assets/factions/humans/buildings/town_hall_l03_fx_busch0_v03.png'),
  'town_hall_l03_fx_busch1_v03.png': require('../assets/factions/humans/buildings/town_hall_l03_fx_busch1_v03.png'),
  'town_hall_l03_fx_busch2_v03.png': require('../assets/factions/humans/buildings/town_hall_l03_fx_busch2_v03.png'),
  'town_hall_l03_fx_glanz_v03.png': require('../assets/factions/humans/buildings/town_hall_l03_fx_glanz_v03.png'),
  'town_hall_l03_fx_licht_a_v03.png': require('../assets/factions/humans/buildings/town_hall_l03_fx_licht_a_v03.png'),
  'town_hall_l03_fx_licht_b_v03.png': require('../assets/factions/humans/buildings/town_hall_l03_fx_licht_b_v03.png'),
  'town_hall_l03_v03.png': require('../assets/factions/humans/buildings/town_hall_l03_v03.png'),
  'town_hall_l04_fx_ban1_v03.png': require('../assets/factions/humans/buildings/town_hall_l04_fx_ban1_v03.png'),
  'town_hall_l04_fx_busch0_v03.png': require('../assets/factions/humans/buildings/town_hall_l04_fx_busch0_v03.png'),
  'town_hall_l04_fx_busch1_v03.png': require('../assets/factions/humans/buildings/town_hall_l04_fx_busch1_v03.png'),
  'town_hall_l04_fx_fahne1_tuch_v03.png': require('../assets/factions/humans/buildings/town_hall_l04_fx_fahne1_tuch_v03.png'),
  'town_hall_l04_fx_fahne2_tuch_v03.png': require('../assets/factions/humans/buildings/town_hall_l04_fx_fahne2_tuch_v03.png'),
  'town_hall_l04_fx_glanz_v03.png': require('../assets/factions/humans/buildings/town_hall_l04_fx_glanz_v03.png'),
  'town_hall_l04_fx_licht_a_v03.png': require('../assets/factions/humans/buildings/town_hall_l04_fx_licht_a_v03.png'),
  'town_hall_l04_fx_licht_b_v03.png': require('../assets/factions/humans/buildings/town_hall_l04_fx_licht_b_v03.png'),
  'town_hall_l04_fx_schwebe0_v03.png': require('../assets/factions/humans/buildings/town_hall_l04_fx_schwebe0_v03.png'),
  'town_hall_l04_fx_schwebe1_v03.png': require('../assets/factions/humans/buildings/town_hall_l04_fx_schwebe1_v03.png'),
  'town_hall_l04_fx_schwebe2_v03.png': require('../assets/factions/humans/buildings/town_hall_l04_fx_schwebe2_v03.png'),
  'town_hall_l04_fx_spitzkristall_v03.png': require('../assets/factions/humans/buildings/town_hall_l04_fx_spitzkristall_v03.png'),
  'town_hall_l04_v03.png': require('../assets/factions/humans/buildings/town_hall_l04_v03.png'),
  'town_hall_l05_fx_ban2_v03.png': require('../assets/factions/humans/buildings/town_hall_l05_fx_ban2_v03.png'),
  'town_hall_l05_fx_busch0_v03.png': require('../assets/factions/humans/buildings/town_hall_l05_fx_busch0_v03.png'),
  'town_hall_l05_fx_busch1_v03.png': require('../assets/factions/humans/buildings/town_hall_l05_fx_busch1_v03.png'),
  'town_hall_l05_fx_fahne1_tuch_v03.png': require('../assets/factions/humans/buildings/town_hall_l05_fx_fahne1_tuch_v03.png'),
  'town_hall_l05_fx_fahne2_tuch_v03.png': require('../assets/factions/humans/buildings/town_hall_l05_fx_fahne2_tuch_v03.png'),
  'town_hall_l05_fx_glanz_v03.png': require('../assets/factions/humans/buildings/town_hall_l05_fx_glanz_v03.png'),
  'town_hall_l05_fx_licht_a_v03.png': require('../assets/factions/humans/buildings/town_hall_l05_fx_licht_a_v03.png'),
  'town_hall_l05_fx_licht_b_v03.png': require('../assets/factions/humans/buildings/town_hall_l05_fx_licht_b_v03.png'),
  'town_hall_l05_v03.png': require('../assets/factions/humans/buildings/town_hall_l05_v03.png'),
  'town_hall_l06_fx_ban1_v03.png': require('../assets/factions/humans/buildings/town_hall_l06_fx_ban1_v03.png'),
  'town_hall_l06_fx_busch0_v03.png': require('../assets/factions/humans/buildings/town_hall_l06_fx_busch0_v03.png'),
  'town_hall_l06_fx_busch1_v03.png': require('../assets/factions/humans/buildings/town_hall_l06_fx_busch1_v03.png'),
  'town_hall_l06_fx_glanz_v03.png': require('../assets/factions/humans/buildings/town_hall_l06_fx_glanz_v03.png'),
  'town_hall_l06_fx_insel_l_v03.png': require('../assets/factions/humans/buildings/town_hall_l06_fx_insel_l_v03.png'),
  'town_hall_l06_fx_insel_r_v03.png': require('../assets/factions/humans/buildings/town_hall_l06_fx_insel_r_v03.png'),
  'town_hall_l06_fx_licht_a_v03.png': require('../assets/factions/humans/buildings/town_hall_l06_fx_licht_a_v03.png'),
  'town_hall_l06_fx_licht_b_v03.png': require('../assets/factions/humans/buildings/town_hall_l06_fx_licht_b_v03.png'),
  'town_hall_l06_fx_licht_schwebeturm_v03.png': require('../assets/factions/humans/buildings/town_hall_l06_fx_licht_schwebeturm_v03.png'),
  'town_hall_l06_fx_schwebeturm_v03.png': require('../assets/factions/humans/buildings/town_hall_l06_fx_schwebeturm_v03.png'),
  'town_hall_l06_fx_wolke0_v03.png': require('../assets/factions/humans/buildings/town_hall_l06_fx_wolke0_v03.png'),
  'town_hall_l06_fx_wolke1_v03.png': require('../assets/factions/humans/buildings/town_hall_l06_fx_wolke1_v03.png'),
  'town_hall_l06_fx_wolke_h_v03.png': require('../assets/factions/humans/buildings/town_hall_l06_fx_wolke_h_v03.png'),
  'town_hall_l06_v03.png': require('../assets/factions/humans/buildings/town_hall_l06_v03.png'),
  'town_hall_l07_fx_ban1_v03.png': require('../assets/factions/humans/buildings/town_hall_l07_fx_ban1_v03.png'),
  'town_hall_l07_fx_gewitter0_v03.png': require('../assets/factions/humans/buildings/town_hall_l07_fx_gewitter0_v03.png'),
  'town_hall_l07_fx_gewitter1_v03.png': require('../assets/factions/humans/buildings/town_hall_l07_fx_gewitter1_v03.png'),
  'town_hall_l07_fx_glanz_v03.png': require('../assets/factions/humans/buildings/town_hall_l07_fx_glanz_v03.png'),
  'town_hall_l07_fx_licht_a_v03.png': require('../assets/factions/humans/buildings/town_hall_l07_fx_licht_a_v03.png'),
  'town_hall_l07_fx_licht_b_v03.png': require('../assets/factions/humans/buildings/town_hall_l07_fx_licht_b_v03.png'),
  'town_hall_l07_v03.png': require('../assets/factions/humans/buildings/town_hall_l07_v03.png'),
  'town_hall_l08_fx_ban1_v03.png': require('../assets/factions/humans/buildings/town_hall_l08_fx_ban1_v03.png'),
  'town_hall_l08_fx_busch0_v03.png': require('../assets/factions/humans/buildings/town_hall_l08_fx_busch0_v03.png'),
  'town_hall_l08_fx_busch1_v03.png': require('../assets/factions/humans/buildings/town_hall_l08_fx_busch1_v03.png'),
  'town_hall_l08_fx_fahne2_tuch_v03.png': require('../assets/factions/humans/buildings/town_hall_l08_fx_fahne2_tuch_v03.png'),
  'town_hall_l08_fx_fahne_tuch_v03.png': require('../assets/factions/humans/buildings/town_hall_l08_fx_fahne_tuch_v03.png'),
  'town_hall_l08_fx_glanz_v03.png': require('../assets/factions/humans/buildings/town_hall_l08_fx_glanz_v03.png'),
  'town_hall_l08_fx_licht_a_v03.png': require('../assets/factions/humans/buildings/town_hall_l08_fx_licht_a_v03.png'),
  'town_hall_l08_fx_licht_b_v03.png': require('../assets/factions/humans/buildings/town_hall_l08_fx_licht_b_v03.png'),
  'town_hall_l08_fx_sonne_strahlen2_v03.png': require('../assets/factions/humans/buildings/town_hall_l08_fx_sonne_strahlen2_v03.png'),
  'town_hall_l08_fx_sonne_strahlen_v03.png': require('../assets/factions/humans/buildings/town_hall_l08_fx_sonne_strahlen_v03.png'),
  'town_hall_l08_v03.png': require('../assets/factions/humans/buildings/town_hall_l08_v03.png'),
  'town_hall_l09_fx_ban1_v03.png': require('../assets/factions/humans/buildings/town_hall_l09_fx_ban1_v03.png'),
  'town_hall_l09_fx_busch0_v03.png': require('../assets/factions/humans/buildings/town_hall_l09_fx_busch0_v03.png'),
  'town_hall_l09_fx_busch1_v03.png': require('../assets/factions/humans/buildings/town_hall_l09_fx_busch1_v03.png'),
  'town_hall_l09_fx_glanz_v03.png': require('../assets/factions/humans/buildings/town_hall_l09_fx_glanz_v03.png'),
  'town_hall_l09_fx_licht_a_v03.png': require('../assets/factions/humans/buildings/town_hall_l09_fx_licht_a_v03.png'),
  'town_hall_l09_fx_licht_b_v03.png': require('../assets/factions/humans/buildings/town_hall_l09_fx_licht_b_v03.png'),
  'town_hall_l09_fx_mond_v03.png': require('../assets/factions/humans/buildings/town_hall_l09_fx_mond_v03.png'),
  'town_hall_l09_fx_planet_v03.png': require('../assets/factions/humans/buildings/town_hall_l09_fx_planet_v03.png'),
  'town_hall_l09_v03.png': require('../assets/factions/humans/buildings/town_hall_l09_v03.png'),
  'town_hall_l10_fx_ban1_v03.png': require('../assets/factions/humans/buildings/town_hall_l10_fx_ban1_v03.png'),
  'town_hall_l10_fx_busch0_v03.png': require('../assets/factions/humans/buildings/town_hall_l10_fx_busch0_v03.png'),
  'town_hall_l10_fx_busch1_v03.png': require('../assets/factions/humans/buildings/town_hall_l10_fx_busch1_v03.png'),
  'town_hall_l10_fx_fahne1_tuch_v03.png': require('../assets/factions/humans/buildings/town_hall_l10_fx_fahne1_tuch_v03.png'),
  'town_hall_l10_fx_fahne2_tuch_v03.png': require('../assets/factions/humans/buildings/town_hall_l10_fx_fahne2_tuch_v03.png'),
  'town_hall_l10_fx_fluegel-1_v03.png': require('../assets/factions/humans/buildings/town_hall_l10_fx_fluegel-1_v03.png'),
  'town_hall_l10_fx_fluegel1_v03.png': require('../assets/factions/humans/buildings/town_hall_l10_fx_fluegel1_v03.png'),
  'town_hall_l10_fx_glanz_v03.png': require('../assets/factions/humans/buildings/town_hall_l10_fx_glanz_v03.png'),
  'town_hall_l10_fx_licht_a_v03.png': require('../assets/factions/humans/buildings/town_hall_l10_fx_licht_a_v03.png'),
  'town_hall_l10_fx_licht_b_v03.png': require('../assets/factions/humans/buildings/town_hall_l10_fx_licht_b_v03.png'),
  'town_hall_l10_fx_schein_back_v03.png': require('../assets/factions/humans/buildings/town_hall_l10_fx_schein_back_v03.png'),
  'town_hall_l10_fx_schein_front_v03.png': require('../assets/factions/humans/buildings/town_hall_l10_fx_schein_front_v03.png'),
  'town_hall_l10_v03.png': require('../assets/factions/humans/buildings/town_hall_l10_v03.png'),
};

interface LevelEntry {
  file: string;
  anchor: [number, number];
  displayWidth: number;
  contentBox: ContentBox;
  effects: EffectsEntry | null;
}

/** Effekte ohne Bilder (die Ebenen-Bilder werden erst beim Laden ergänzt). */
interface EffectsEntry extends Omit<BuildingEffects, 'layers'> {
  layers: (Omit<EffectLayer, 'image'> & { file: string })[];
}

/**
 * Alle Level-Master stammen aus derselben Blender-Kamera (Leinwand 484 Weltpixel
 * breit, Grundriss ±2 Felder). Der Auswahlring folgt dem Grundriss, nicht dem
 * Zuschnitt des Bildes — sonst schrumpft er mit jedem engeren Zuschnitt.
 */
const LEVEL_RING_RADIUS = 484 * 0.26;

/** Ein geladenes Level-Sprite: Bild + seine eigene Platzierung. */
export interface LevelBuildingSprite {
  image: SkImage;
  /** Anker in 0..1 der Leinwand = Grundrissmitte (der Renderer ankert auf footprintCenter). */
  anchor: [number, number];
  /** Anzeigebreite in Weltpixeln bei Zoom 1 — ersetzt buildingDisplayWidth × Typ-Faktor. */
  displayWidth: number;
  /** Opake Bildfläche [l, t, r, b] in 0..1 (Kamera-Klemmung, Culling), inkl. bewegter Ebenen. */
  contentBox: ContentBox;
  /** Radius des Auswahlrings in Weltpixeln. */
  ringRadius: number;
  /** Bewegte Ebenen, Blitz, Rauch, Lampenschein (null = keine). */
  effects: BuildingEffects | null;
}

const isVec2 = (v: unknown): v is Vec2 =>
  Array.isArray(v) && v.length === 2 && typeof v[0] === 'number' && typeof v[1] === 'number';

const isNum = (...v: unknown[]): boolean => v.every((x) => typeof x === 'number' && Number.isFinite(x));

/** Punkte mit Radius und Farbe; null = ein Eintrag ist kaputt. */
function parseSpots(list: { at?: number[]; r?: number; color?: string }[] | undefined): EffectSpot[] | null {
  const out: EffectSpot[] = [];
  for (const g of list ?? []) {
    if (!isVec2(g.at) || typeof g.r !== 'number' || typeof g.color !== 'string') return null;
    out.push({ at: g.at, r: g.r, color: g.color });
  }
  return out;
}

const CLOTHS = ['flag', 'banner', 'bush'];
const ORBIT_KINDS = ['dot', 'star', 'bird', 'ball'];
const PART_KINDS = ['ember', 'mote', 'star', 'rain', 'feather', 'meteor'];

/**
 * Effekt-Block prüfen. null = keine Effekte; undefined = kaputt (dann fällt der
 * ganze Level-Eintrag weg, statt ein Gebäude ohne seine Ebenen zu zeigen).
 */
function parseEffects(fx: ManifestEffects | undefined): EffectsEntry | null | undefined {
  if (!fx) return null;
  const layers: EffectsEntry['layers'] = [];
  for (const l of fx.layers ?? []) {
    const box = l.box;
    if (LEVEL_SOURCES[l.file] === undefined || !Array.isArray(box) || box.length !== 4) return undefined;
    if (l.pivot !== undefined && !isVec2(l.pivot)) return undefined;
    if (l.move !== undefined && !isVec2(l.move)) return undefined;
    if (l.cloth !== undefined && !CLOTHS.includes(l.cloth)) return undefined;
    if (l.kind !== undefined && l.kind !== 'light' && l.kind !== 'shine') return undefined;
    if (l.windows?.some((w) => w.length !== 3 || !isNum(...w))) return undefined;
    layers.push({
      file: l.file,
      box: [box[0]!, box[1]!, box[2]!, box[3]!],
      z: l.z === 'back' ? 'back' : 'front',
      move: l.move as Vec2 | undefined,
      period: l.period,
      phase: l.phase,
      spin: l.spin,
      swing: l.swing,
      ring: l.ring,
      pivot: l.pivot as Vec2 | undefined,
      cloth: l.cloth as EffectLayer['cloth'],
      amp: l.amp,
      kind: l.kind as EffectLayer['kind'],
      windows: l.windows as EffectLayer['windows'],
      warm: l.warm,
    });
  }
  const glows = parseSpots(fx.glows);
  const twinkles = parseSpots(fx.twinkles);
  const arcs = parseSpots(fx.arcs);
  if (!glows || !twinkles || !arcs) return undefined;
  const clocks: BuildingEffects['clocks'] = [];
  for (const k of fx.clocks ?? []) {
    if (!isVec2(k.c) || !isVec2(k.u) || !isVec2(k.v)) return undefined;
    clocks.push({ c: k.c, u: k.u, v: k.v });
  }
  const orbits: BuildingEffects['orbits'] = [];
  for (const q of fx.orbits ?? []) {
    if (!isVec2(q.c) || !isVec2(q.u) || !isVec2(q.v) || !isNum(q.du, q.dv, q.n, q.period, q.r)) return undefined;
    if (typeof q.color !== 'string' || !ORBIT_KINDS.includes(q.kind ?? '')) return undefined;
    orbits.push(q as EffectOrbit);
  }
  const parts: BuildingEffects['parts'] = [];
  for (const q of fx.parts ?? []) {
    if (!isVec2(q.at) || !isNum(q.w, q.h, q.n, q.period)) return undefined;
    if (typeof q.color !== 'string' || !PART_KINDS.includes(q.kind ?? '')) return undefined;
    parts.push(q as EffectParts);
  }
  const smoke: Vec2[] = [];
  for (const p of fx.smoke ?? []) {
    if (!isVec2(p)) return undefined;
    smoke.push(p);
  }
  let lightning: BuildingEffects['lightning'];
  if (fx.lightning) {
    const lt = fx.lightning;
    if (typeof lt.every !== 'number' || typeof lt.color !== 'string') return undefined;
    const bolts: NonNullable<BuildingEffects['lightning']>['bolts'] = [];
    for (const b of lt.bolts ?? []) {
      if (!isVec2(b.a) || !isVec2(b.b) || typeof b.layer !== 'number' || !layers[b.layer]) return undefined;
      bolts.push({ a: b.a, b: b.b, layer: b.layer });
    }
    lightning = { every: lt.every, color: lt.color, bolts };
  }
  const warps: BuildingEffects['warps'] = [];
  for (const q of fx.warps ?? []) {
    if (q.box?.length !== 4 || !isNum(...q.box, q.amp) || !CLOTHS.includes(q.cloth ?? '')) return undefined;
    warps.push({ box: q.box as EffectWarp['box'], cloth: q.cloth as EffectWarp['cloth'], amp: q.amp!, flip: q.flip === true });
  }
  return { layers, glows, smoke, lightning, clocks, twinkles, orbits, parts, arcs, warps };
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
      const effects = parseEffects(e.effects);
      if (effects === undefined) continue;
      byLevel.set(Number(lv), {
        file: e.file,
        anchor: [a[0]!, a[1]!],
        displayWidth: e.display_width,
        contentBox: [cb[0]!, cb[1]!, cb[2]!, cb[3]!],
        effects,
      });
    }
    if (byLevel.size > 0) out.set(type, byLevel);
  }
  return out;
})();

/** Bereits dekodierte Level-Bilder (pro Datei einmal, nur die tatsächlich gebrauchten). */
const levelImageCache = new Map<string, SkImage>();
/** Fertige Sprites je Level-Eintrag → dasselbe Objekt bei jedem Wiedersehen (React.memo). */
const levelSpriteCache = new Map<LevelEntry, LevelBuildingSprite>();
const imgFactory = Skia.Image.MakeImageFromEncoded.bind(Skia.Image);

function filesOf(entry: LevelEntry): string[] {
  return [entry.file, ...(entry.effects?.layers.map((l) => l.file) ?? [])];
}

/** Sprite bauen, sobald ALLE Bilder des Levels dekodiert sind (sonst null). */
function spriteFromCache(entry: LevelEntry): LevelBuildingSprite | null {
  const done = levelSpriteCache.get(entry);
  if (done) return done;
  const image = levelImageCache.get(entry.file);
  if (!image) return null;
  let effects: BuildingEffects | null = null;
  if (entry.effects) {
    const layers: EffectLayer[] = [];
    for (const { file, ...rest } of entry.effects.layers) {
      const img = levelImageCache.get(file);
      if (!img) return null;
      layers.push({ ...rest, image: img });
    }
    effects = { ...entry.effects, layers };
  }
  const sprite: LevelBuildingSprite = {
    image,
    anchor: entry.anchor,
    displayWidth: entry.displayWidth,
    contentBox: entry.contentBox,
    ringRadius: LEVEL_RING_RADIUS,
    effects,
  };
  levelSpriteCache.set(entry, sprite);
  return sprite;
}

/**
 * Sprite eines Gebäudes für GENAU ein Level. Lädt nur die Bilder dieses Levels
 * (Grundbild + seine Effekt-Ebenen). Liefert null, solange es dafür keinen
 * Manifest-Eintrag gibt (→ der Aufrufer nimmt das alte Einzelbild als Fallback).
 * Beim Levelwechsel bleibt das alte Bild MIT seiner alten Platzierung stehen, bis
 * ALLE neuen Bilder dekodiert sind — so springt beim Upgrade nichts, und es
 * erscheint nie ein Grundbild ohne seine Wolken/Ebenen.
 */
export function useBuildingLevelSprite(type: string, level: number | undefined): LevelBuildingSprite | null {
  const entry = level === undefined ? undefined : LEVEL_TABLE.get(type)?.get(level);
  const [loaded, setLoaded] = useState<LevelBuildingSprite | null>(() => (entry ? spriteFromCache(entry) : null));
  useEffect(() => {
    if (!entry) return;
    const hit = spriteFromCache(entry);
    if (hit) {
      setLoaded(hit);
      return;
    }
    let alive = true;
    Promise.all(
      filesOf(entry).map(async (file) => {
        if (levelImageCache.has(file)) return;
        const img = await loadData<SkImage>(LEVEL_SOURCES[file], imgFactory);
        if (img) levelImageCache.set(file, img);
      }),
    ).then(() => {
      const sprite = spriteFromCache(entry);
      if (alive && sprite) setLoaded(sprite);
    });
    return () => {
      alive = false;
    };
  }, [entry]);
  return entry ? loaded : null;
}
