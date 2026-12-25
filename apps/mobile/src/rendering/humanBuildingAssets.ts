import { useCallback, useEffect, useMemo, useState } from 'react';
import type { SkImage } from '@shopify/react-native-skia';
import { footprintTiles } from '@village-wars/shared';
import { LEVEL_SOURCES } from './buildingLevelSources';
import { loadImage } from './imageCache';
import { SITE_PREFIX } from './constructionSite';
import type { ContentBox } from './spriteContentBox';
import type { BuildingEffects, EffectLayer, EffectOrbit, EffectParts, EffectShot, EffectSpot, EffectWarp, Vec2 } from './buildingEffects';

/**
 * Lädt die MENSCHEN-Gebäude: jedes Gebäude hat ein eigenes Bild je Stufe
 * (Blender-Renders im Anime-Look) mit Anker, Größe und bewegten Ebenen aus der
 * manifest.json. Fehlt für einen Typ ein Bild (Spezialgebäude, andere Fraktionen),
 * zeichnet der Renderer die prozedurale Vektor-Optik.
 */

const manifest = require('../assets/factions/humans/manifest.json') as {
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
    kind?: string; windows?: number[][]; warm?: boolean; slots?: number[]; rest?: boolean;
    turn?: number; cols?: number; load?: boolean; open?: boolean;
  }[];
  glows?: { at?: number[]; r?: number; color?: string; open?: boolean }[];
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
  shot?: { kind?: string; color?: string; core?: string; r?: number; muzzles?: number[][] };
}

// Welches Bild zu welchem Level gehört, steht im Manifest (`building_levels`).
// Die require()-Liste dazu (buildingLevelSources.ts) schreibt der Export:
// design/blender/_scripts/town_hall_export.py. Neues Gebäude = nur exportieren.
// Geladen werden NUR die Bilder der Levels, die gerade zu sehen sind.

interface LevelEntry {
  type: string;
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
 * Radius des Auswahlrings je Feld Grundrissbreite (Weltpixel). Der Ring folgt dem
 * Grundriss, nicht dem Zuschnitt des Bildes — sonst schrumpft er mit jedem engeren Zuschnitt.
 */
const RING_PER_TILE = (484 * 0.26) / 4;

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
function parseSpots(list: { at?: number[]; r?: number; color?: string; open?: boolean }[] | undefined): EffectSpot[] | null {
  const out: EffectSpot[] = [];
  for (const g of list ?? []) {
    if (!isVec2(g.at) || typeof g.r !== 'number' || typeof g.color !== 'string') return null;
    out.push({ at: g.at, r: g.r, color: g.color, open: g.open });
  }
  return out;
}

const CLOTHS = ['flag', 'banner', 'bush'];
const ORBIT_KINDS = ['dot', 'star', 'bird', 'ball'];
const SHOT_KINDS = ['bolt', 'ball', 'orb', 'lightning', 'beam'];
const PART_KINDS = ['ember', 'mote', 'star', 'rain', 'meteor'];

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
    if (l.slots !== undefined && (!Array.isArray(l.slots) || l.slots.length === 0 || !isNum(l.period, ...l.slots))) return undefined;
    if (l.turn !== undefined && !(isNum(l.turn, l.cols) && l.turn > 0 && l.cols! > 0)) return undefined;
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
      slots: l.slots,
      rest: l.rest,
      pivot: l.pivot as Vec2 | undefined,
      cloth: l.cloth as EffectLayer['cloth'],
      amp: l.amp,
      kind: l.kind as EffectLayer['kind'],
      windows: l.windows as EffectLayer['windows'],
      warm: l.warm,
      turn: l.turn,
      cols: l.cols,
      load: l.load,
      open: l.open,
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
  let shot: BuildingEffects['shot'];
  if (fx.shot) {
    const q = fx.shot;
    // Eine Mündung je Richtung der Waffe; feste Waffen haben genau eine.
    const n = layers.find((l) => l.turn)?.turn ?? 1;
    if (!SHOT_KINDS.includes(q.kind ?? '') || typeof q.color !== 'string' || typeof q.core !== 'string' || !isNum(q.r)) return undefined;
    if (q.muzzles?.length !== n || !q.muzzles.every(isVec2)) return undefined;
    shot = q as EffectShot;
  }
  return { layers, glows, smoke, lightning, clocks, twinkles, orbits, parts, arcs, warps, shot };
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
        type,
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
    effects = { ...entry.effects, layers, soot: entry.type.startsWith('ruin_') };
  }
  const sprite: LevelBuildingSprite = {
    image,
    anchor: entry.anchor,
    displayWidth: entry.displayWidth,
    contentBox: entry.contentBox,
    ringRadius: (entry.type.startsWith(SITE_PREFIX) ? Number(entry.type.slice(SITE_PREFIX.length)) : footprintTiles(entry.type)[0]) * RING_PER_TILE,
    effects,
  };
  levelSpriteCache.set(entry, sprite);
  return sprite;
}

const closedCache = new WeakMap<LevelBuildingSprite, LevelBuildingSprite>();

/** Dungeon-Tor im verschlossenen Zustand: ohne Wirbel, Feuer und Runenlicht (alles, was `open` trägt). */
export function closedSprite(sprite: LevelBuildingSprite): LevelBuildingSprite {
  let out = closedCache.get(sprite);
  if (!out) {
    const fx = sprite.effects;
    const layers = fx?.layers.filter((l) => !l.open) ?? [];
    out = !fx ? sprite : {
      ...sprite,
      effects: {
        ...fx,
        layers,
        glows: fx.glows.filter((g) => !g.open),
        parts: fx.parts.filter((p) => !p.open),
        // Blitze hängen an einer Ebene; deren Nummer ändert sich, wenn Ebenen wegfallen.
        lightning: fx.lightning && { ...fx.lightning, bolts: fx.lightning.bolts.map((b) => ({ ...b, layer: layers.indexOf(fx.layers[b.layer]!) })) },
      },
    };
    closedCache.set(sprite, out);
  }
  return out;
}

/**
 * Stufenbild eines Gebäudes. undefined = lädt noch (nichts zeichnen, sonst blitzt ein
 * falsches Gebäude auf); null = gibt es nicht (→ Vektor-Optik).
 */
export type LevelSpriteLookup = (type: string, level: number) => LevelBuildingSprite | null | undefined;

/** Bilder der Auswahl („typ|stufe,…") laden; ein defektes Bild hält die anderen nicht auf. */
function loadLevels(wanted: string): Promise<unknown> {
  const files = wanted.split(',').flatMap((key) => {
    const [type = '', level] = key.split('|');
    const entry = LEVEL_TABLE.get(type)?.get(Number(level));
    return entry ? filesOf(entry).filter((file) => !levelImageCache.has(file)) : [];
  });
  return Promise.allSettled(files.map(async (file) => {
    const img = await loadImage(LEVEL_SOURCES[file]!);
    if (img) levelImageCache.set(file, img);
  }));
}

/** Stufenbilder vorab laden (Gegnersuche), damit die Kampfkarte sofort vollständig ist. */
export function preloadBuildingLevels(buildings: readonly { type: string; level: number }[]): void {
  void loadLevels([...new Set(buildings.map((b) => `${b.type}|${b.level}`))].join(','));
}

/**
 * Stufenbilder für alle Gebäude der Liste; geladen werden nur die vorkommenden
 * Kombinationen aus Typ und Level (Grundbild + Effekt-Ebenen).
 * Fehlt das Bild eines Levels noch, gilt solange das nächstniedrigere geladene
 * MIT seiner eigenen Platzierung — so springt beim Upgrade nichts, und es
 * erscheint nie ein Grundbild ohne seine Wolken/Ebenen.
 * Referenzstabil: die Funktion wechselt nur, wenn andere Bilder gebraucht oder fertig werden.
 */
export function useBuildingLevelSprites(buildings: readonly { building_type: string; level: number }[]): LevelSpriteLookup {
  const wanted = useMemo(
    () => [...new Set(buildings.filter((b) => LEVEL_TABLE.get(b.building_type)?.has(b.level)).map((b) => `${b.building_type}|${b.level}`))].sort().join(','),
    [buildings],
  );
  /** Die Auswahl, deren Bilder zuletzt fertig wurden (auch wenn einzelne defekt sind). */
  const [ready, setReady] = useState('');
  useEffect(() => {
    let alive = true;
    // Erst melden, wenn alles da ist: ein Neuaufbau statt einer je Bild.
    void loadLevels(wanted).then(() => {
      if (alive) setReady(wanted);
    });
    return () => {
      alive = false;
    };
  }, [wanted]);
  return useCallback(
    (type, level) => {
      const levels = LEVEL_TABLE.get(type);
      if (!levels?.has(level)) return null;
      for (let l = level; l > 0; l--) {
        const entry = levels.get(l);
        const sprite = entry && spriteFromCache(entry);
        if (sprite) return sprite;
      }
      return ready === wanted ? null : undefined;
    },
    [wanted, ready],
  );
}
