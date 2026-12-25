import { useEffect, useState } from 'react';
import type { SkImage } from '@shopify/react-native-skia';
import { unitDisplayWidth, type UnitFacing } from '@village-wars/shared';
import { cachedImage, preloadImages } from './imageCache';

/**
 * BEWEGUNGEN DER EINHEITEN: je Typ und Blickrichtung EIN Sammelbild mit allen Bildern
 * (stehen, laufen, zwei Angriffe, jubeln, fallen), dazu die Lage jedes Teilbilds in
 * bewegung.json. Beides erzeugt design/blender/_scripts/einheit_export.py aus den
 * abgenommenen Figuren. Geladen werden nur die Typen, die im Kampf vorkommen.
 */

/** Ausschnitt im Sammelbild und Fußpunkt darin: [x, y, b, h, fußX, fußY] in Bildpixeln. */
type Frame = readonly [number, number, number, number, number, number];
export interface UnitClip {
  fps: number;
  loop: boolean;
  frames: readonly Frame[];
  /** Zeitpunkte (s ab Clipbeginn), zu denen ein Hieb trifft bzw. der Pfeil abfliegt. */
  hits: readonly number[];
  arrow: boolean;
  /** Wirft Steinkugeln: Abflugpunkt relativ zum Fußpunkt (Weltpixel), sonst null. */
  stone: readonly [number, number] | null;
  /** Heilt statt anzugreifen: je Zeitpunkt der Startpunkt des Lichts relativ zum Fußpunkt (Weltpixel), sonst null. */
  heal: readonly (readonly [number, number])[] | null;
  /** Zaubert: je Zeitpunkt der Startpunkt des Sterns relativ zum Fußpunkt (Weltpixel), sonst null. */
  star: readonly (readonly [number, number])[] | null;
  /** Schickt eine Flammensichel vom Schwert: ebenso je Zeitpunkt der Startpunkt, sonst null. */
  flame: readonly (readonly [number, number])[] | null;
  /** Heilt nebenbei, während sie steht, läuft oder kämpft: Zeitpunkte (s) und Startpunkte des Heil-Lichts, sonst null. */
  aid: { at: readonly number[]; from: readonly (readonly [number, number])[] } | null;
}
export interface UnitSheet {
  image: SkImage;
  /** Bildpixel → Weltpixel. */
  scale: number;
  /** Oberkante der stehenden Figur über dem Fußpunkt (Weltpixel), ohne aufrecht getragene Lanze. */
  top: number;
  /** Halbe Breite des Bodenschattens und Reichweite eines Hiebs (Weltpixel). */
  shadow: number;
  reach: number;
  /** So weit weicht die Figur beim Schlagen zurück (Weltpixel). */
  stand: number;
  clips: Record<string, UnitClip>;
}
/** Schlüssel: `typ|blickrichtung`. */
export type UnitSheets = Record<string, UnitSheet>;

const DATA = require('../assets/factions/humans/units/bewegung.json') as Record<string, {
  ppu: number;
  /** Nur wo eine Einheit vom Üblichen abweicht (Reiterin), in Figur-Einheiten: Scheitel, Schatten, Reichweite, Abstand beim Schlagen; platz = Platzbedarf (Fußsoldat 1). */
  oben?: number; schatten?: number; stich?: number; abstand?: number; platz?: number;
  clips: Record<string, { fps: number; n: number; loop: boolean; schuss?: number[]; pfeil?: boolean;
    /** Wie viele Takte jedes Bild steht (fehlt = je einen); Abflugpunkt der Steinkugel in Figur-Einheiten. */
    takte?: number[]; stein?: Record<UnitFacing, readonly [number, number]>;
    /** Startpunkte des Heil-Lichts je Zeitpunkt in `schuss`, in Figur-Einheiten. */
    heil?: Record<UnitFacing, readonly (readonly [number, number])[]>;
    /** Ebenso für die Zaubersterne des Magiers. */
    stern?: Record<UnitFacing, readonly (readonly [number, number])[]>;
    /** Und für die Flammensichel des Erzengels; `segen`: sein Heil-Licht, `t` = Zeitpunkte. */
    flamme?: Record<UnitFacing, readonly (readonly [number, number])[]>;
    segen?: Record<UnitFacing, readonly (readonly [number, number])[]> & { t: readonly number[] } }>;
  richtungen: Record<UnitFacing, Record<string, Frame[]>>;
}>;

/** `require()` braucht feste Texte, deshalb steht jedes Bild einzeln hier. */
/** Platzbedarf neben anderen Figuren, Fußsoldat = 1: Ein Pferd braucht mehr. */
export const unitRoom = (type: string): number => DATA[type]?.platz ?? 1;

const SOURCES: Record<string, Record<UnitFacing, number>> = {
  archangel: {
    az45: require('../assets/factions/humans/units/archangel_az45.webp'),
    az135: require('../assets/factions/humans/units/archangel_az135.webp'),
    az225: require('../assets/factions/humans/units/archangel_az225.webp'),
    az315: require('../assets/factions/humans/units/archangel_az315.webp'),
  },
  archer: {
    az45: require('../assets/factions/humans/units/archer_az45.webp'),
    az135: require('../assets/factions/humans/units/archer_az135.webp'),
    az225: require('../assets/factions/humans/units/archer_az225.webp'),
    az315: require('../assets/factions/humans/units/archer_az315.webp'),
  },
  catapult: {
    az45: require('../assets/factions/humans/units/catapult_az45.webp'),
    az135: require('../assets/factions/humans/units/catapult_az135.webp'),
    az225: require('../assets/factions/humans/units/catapult_az225.webp'),
    az315: require('../assets/factions/humans/units/catapult_az315.webp'),
  },
  axeman: {
    az45: require('../assets/factions/humans/units/axeman_az45.webp'),
    az135: require('../assets/factions/humans/units/axeman_az135.webp'),
    az225: require('../assets/factions/humans/units/axeman_az225.webp'),
    az315: require('../assets/factions/humans/units/axeman_az315.webp'),
  },
  crossbowman: {
    az45: require('../assets/factions/humans/units/crossbowman_az45.webp'),
    az135: require('../assets/factions/humans/units/crossbowman_az135.webp'),
    az225: require('../assets/factions/humans/units/crossbowman_az225.webp'),
    az315: require('../assets/factions/humans/units/crossbowman_az315.webp'),
  },
  healer: {
    az45: require('../assets/factions/humans/units/healer_az45.webp'),
    az135: require('../assets/factions/humans/units/healer_az135.webp'),
    az225: require('../assets/factions/humans/units/healer_az225.webp'),
    az315: require('../assets/factions/humans/units/healer_az315.webp'),
  },
  knight: {
    az45: require('../assets/factions/humans/units/knight_az45.webp'),
    az135: require('../assets/factions/humans/units/knight_az135.webp'),
    az225: require('../assets/factions/humans/units/knight_az225.webp'),
    az315: require('../assets/factions/humans/units/knight_az315.webp'),
  },
  militia: {
    az45: require('../assets/factions/humans/units/militia_az45.webp'),
    az135: require('../assets/factions/humans/units/militia_az135.webp'),
    az225: require('../assets/factions/humans/units/militia_az225.webp'),
    az315: require('../assets/factions/humans/units/militia_az315.webp'),
  },
  lancer: {
    az45: require('../assets/factions/humans/units/lancer_az45.webp'),
    az135: require('../assets/factions/humans/units/lancer_az135.webp'),
    az225: require('../assets/factions/humans/units/lancer_az225.webp'),
    az315: require('../assets/factions/humans/units/lancer_az315.webp'),
  },
  mage: {
    az45: require('../assets/factions/humans/units/mage_az45.webp'),
    az135: require('../assets/factions/humans/units/mage_az135.webp'),
    az225: require('../assets/factions/humans/units/mage_az225.webp'),
    az315: require('../assets/factions/humans/units/mage_az315.webp'),
  },
  shieldbearer: {
    az45: require('../assets/factions/humans/units/shieldbearer_az45.webp'),
    az135: require('../assets/factions/humans/units/shieldbearer_az135.webp'),
    az225: require('../assets/factions/humans/units/shieldbearer_az225.webp'),
    az315: require('../assets/factions/humans/units/shieldbearer_az315.webp'),
  },
  spearman: {
    az45: require('../assets/factions/humans/units/spearman_az45.webp'),
    az135: require('../assets/factions/humans/units/spearman_az135.webp'),
    az225: require('../assets/factions/humans/units/spearman_az225.webp'),
    az315: require('../assets/factions/humans/units/spearman_az315.webp'),
  },
};

/** Weltpixel je Figur-Einheit: gleicher Maßstab wie bei den abgenommenen Standbildern (512 px = 3,10 Einheiten). */
const PX_PER_FIGURE_UNIT = unitDisplayWidth(512 / 3.1);

const known = (types: readonly string[]) => [...new Set(types)].filter((t) => t in SOURCES).sort();
const sourcesOf = (types: readonly string[]) => types.flatMap((t) => Object.values(SOURCES[t]!));

/** Gibt es für diesen Typ schon eigene Bewegungsbilder? */
export const hasUnitSheet = (type: string): boolean => type in SOURCES;

/** Bilder dieser Typen vorab laden, damit der Kampf fertig bebildert startet. */
export function preloadUnitSheets(types: readonly string[]): void {
  void preloadImages(sourcesOf(known(types)));
}

function build(types: readonly string[]): UnitSheets {
  const out: UnitSheets = {};
  for (const type of types) {
    const { ppu, clips, richtungen, oben, schatten, stich, abstand } = DATA[type]!;
    const scale = PX_PER_FIGURE_UNIT / ppu;
    for (const [facing, source] of Object.entries(SOURCES[type]!) as [UnitFacing, number][]) {
      const image = cachedImage(source);
      if (!image) continue;
      const frames = richtungen[facing];
      out[`${type}|${facing}`] = {
        image, scale, top: oben ? -oben * PX_PER_FIGURE_UNIT : -frames.idle![0]![5] * scale,
        shadow: schatten ? schatten * PX_PER_FIGURE_UNIT : 10, reach: stich ? stich * PX_PER_FIGURE_UNIT : 24,
        stand: (abstand ?? 0) * PX_PER_FIGURE_UNIT,
        clips: Object.fromEntries(Object.entries(frames).map(([name, list]) => {
          const c = clips[name]!;
          const { takte, stein, heil, stern, flamme, segen } = c;
          const from = stein?.[facing];
          const starts = (list?: Record<UnitFacing, readonly (readonly [number, number])[]>) =>
            list?.[facing].map(([x, y]) => [x * PX_PER_FIGURE_UNIT, y * PX_PER_FIGURE_UNIT] as const) ?? null;
          return [name, {
            fps: c.fps, loop: c.loop, hits: c.schuss ?? [], arrow: c.pfeil === true,
            // Ruhige Stellen halten ein Bild mehrere Takte lang: dasselbe Teilbild steht dann mehrmals in der Folge.
            frames: takte ? list.flatMap((f, i) => Array<Frame>(takte[i]!).fill(f)) : list,
            stone: from ? [from[0] * PX_PER_FIGURE_UNIT, from[1] * PX_PER_FIGURE_UNIT] : null,
            heal: starts(heil), star: starts(stern), flame: starts(flamme),
            aid: segen ? { at: segen.t, from: starts(segen)! } : null,
          }];
        })),
      };
    }
  }
  return out;
}

/** Sammelbilder der genannten Typen; Typen ohne Bilder fehlen (der Kampf zeichnet dann die einfache Spielfigur). */
export function useUnitSheets(types: readonly string[]): UnitSheets {
  const key = known(types).join('|');
  const [sheets, setSheets] = useState<UnitSheets>(() => build(key ? key.split('|') : []));
  useEffect(() => {
    if (!key) return undefined;
    let alive = true;
    const list = key.split('|');
    void preloadImages(sourcesOf(list)).then(() => {
      if (alive) setSheets(build(list));
    });
    return () => {
      alive = false;
    };
  }, [key]);
  return sheets;
}
