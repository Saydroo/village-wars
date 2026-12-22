import { useMemo } from 'react';
import type { SkImage } from '@shopify/react-native-skia';
import { preloadImages, useImages } from './imageCache';
import type { UnitFacing, UnitVisualState } from '@village-wars/shared';
import { clipSequence } from './clipSequence';

/**
 * Lädt die MENSCHEN-Einheiten-Sprites als Skia-Bilder — analog zum Gebäude-Weg
 * (humanBuildingAssets.ts), aber je Einheit als FACING-SET: pro Anim-Zustand
 * (idle/walk/attack) × 4 Blickrichtungen (az45/az135/az225/az315), jeweils mit
 * eigenem Fußpunkt-Anker aus manifest.json → unit_poses.
 *
 * BILDFOLGEN (2026-08-23): Ein Zustand×Facing ist jetzt ein **Clip** mit 1..n
 * Frames. Ein Clip mit EINEM Frame verhält sich exakt wie vorher (Standbild,
 * Zeit wird ignoriert) — Attack/Victory/Idle bleiben also unverändert, ohne
 * Sonderbehandlung im Aufrufer. Clips mit mehreren Frames laufen mit fester
 * Bildrate (Manifest, aktuell 10 fps) in sauberer Schleife; die Frame-Wahl geschieht
 * ausschließlich aus der übergebenen Zeit (kein eigener Timer, kein State).
 *
 * RN `require()` braucht statische String-Literale → alle PNGs stehen als feste
 * Literale in ARCHER_FRAMES / MILITIA_FRAMES; die `useImage`-Hooks laufen
 * unkonditional in FESTER Anzahl (RN Hook-Regel). Fehlt für einen Typ ein
 * Pose-Set, rendert der Renderer den prozeduralen Fallback.
 */

const manifest = require('../assets/factions/humans/manifest.json') as {
  unit_poses?: Record<
    string,
    Record<
      string,
      Record<
        string,
        {
          file: string;
          anchor?: number[];
          frames?: {
            count: number;
            fps?: number;
            master?: number;
            anchor?: number[];
            /** Abspielreihenfolge als Indizes in die eindeutigen Frames (Halten = Wiederholen). */
            sequence?: number[];
          };
        }
      >
    >
  >;
};

/** Standard-Bildrate für Bildfolgen, wenn das Manifest nichts anderes sagt. */
export const DEFAULT_CLIP_FPS = 30;

/**
 * BOGENSCHÜTZE (2026-12-21), Anime-Look, alle drei Zustände als Clips aus
 * design/blender/_scripts/archer_export_clips.py (ersetzt den Mixamo-Lauf mit
 * Bogen am Rücken und den alten Custom-Angriff): idle = 1 Frame (Bogen locker
 * in der Hand), walk = 10 Frames (Laufzyklus auf der Stelle), attack = 3
 * Schlüsselbilder (0 Zielen, 1 Lösen, 2 Spannen) mit Abspielreihenfolge aus
 * dem Manifest. Beim Angriff steht die Figur seitlich zum Ziel (der Pfeil
 * zeigt in Blickrichtung). 256px, logische Master-Breite aus dem Manifest im
 * selben Maßstab wie der Milizionär. Nach links schauend = Spiegelbild.
 */
const ARCHER_FRAMES = {
  idle: {
    az45: [
      require('../assets/factions/humans/units/archer_idle_az45_f00.png'),
    ],
    az135: [
      require('../assets/factions/humans/units/archer_idle_az135_f00.png'),
    ],
    az225: [
      require('../assets/factions/humans/units/archer_idle_az225_f00.png'),
    ],
    az315: [
      require('../assets/factions/humans/units/archer_idle_az315_f00.png'),
    ],
  },
  walk: {
    az45: [
      require('../assets/factions/humans/units/archer_walk_az45_f00.png'),
      require('../assets/factions/humans/units/archer_walk_az45_f01.png'),
      require('../assets/factions/humans/units/archer_walk_az45_f02.png'),
      require('../assets/factions/humans/units/archer_walk_az45_f03.png'),
      require('../assets/factions/humans/units/archer_walk_az45_f04.png'),
      require('../assets/factions/humans/units/archer_walk_az45_f05.png'),
      require('../assets/factions/humans/units/archer_walk_az45_f06.png'),
      require('../assets/factions/humans/units/archer_walk_az45_f07.png'),
      require('../assets/factions/humans/units/archer_walk_az45_f08.png'),
      require('../assets/factions/humans/units/archer_walk_az45_f09.png'),
    ],
    az135: [
      require('../assets/factions/humans/units/archer_walk_az135_f00.png'),
      require('../assets/factions/humans/units/archer_walk_az135_f01.png'),
      require('../assets/factions/humans/units/archer_walk_az135_f02.png'),
      require('../assets/factions/humans/units/archer_walk_az135_f03.png'),
      require('../assets/factions/humans/units/archer_walk_az135_f04.png'),
      require('../assets/factions/humans/units/archer_walk_az135_f05.png'),
      require('../assets/factions/humans/units/archer_walk_az135_f06.png'),
      require('../assets/factions/humans/units/archer_walk_az135_f07.png'),
      require('../assets/factions/humans/units/archer_walk_az135_f08.png'),
      require('../assets/factions/humans/units/archer_walk_az135_f09.png'),
    ],
    az225: [
      require('../assets/factions/humans/units/archer_walk_az225_f00.png'),
      require('../assets/factions/humans/units/archer_walk_az225_f01.png'),
      require('../assets/factions/humans/units/archer_walk_az225_f02.png'),
      require('../assets/factions/humans/units/archer_walk_az225_f03.png'),
      require('../assets/factions/humans/units/archer_walk_az225_f04.png'),
      require('../assets/factions/humans/units/archer_walk_az225_f05.png'),
      require('../assets/factions/humans/units/archer_walk_az225_f06.png'),
      require('../assets/factions/humans/units/archer_walk_az225_f07.png'),
      require('../assets/factions/humans/units/archer_walk_az225_f08.png'),
      require('../assets/factions/humans/units/archer_walk_az225_f09.png'),
    ],
    az315: [
      require('../assets/factions/humans/units/archer_walk_az315_f00.png'),
      require('../assets/factions/humans/units/archer_walk_az315_f01.png'),
      require('../assets/factions/humans/units/archer_walk_az315_f02.png'),
      require('../assets/factions/humans/units/archer_walk_az315_f03.png'),
      require('../assets/factions/humans/units/archer_walk_az315_f04.png'),
      require('../assets/factions/humans/units/archer_walk_az315_f05.png'),
      require('../assets/factions/humans/units/archer_walk_az315_f06.png'),
      require('../assets/factions/humans/units/archer_walk_az315_f07.png'),
      require('../assets/factions/humans/units/archer_walk_az315_f08.png'),
      require('../assets/factions/humans/units/archer_walk_az315_f09.png'),
    ],
  },
  attack: {
    az45: [
      require('../assets/factions/humans/units/archer_attack_az45_f00.png'),
      require('../assets/factions/humans/units/archer_attack_az45_f01.png'),
      require('../assets/factions/humans/units/archer_attack_az45_f02.png'),
    ],
    az135: [
      require('../assets/factions/humans/units/archer_attack_az135_f00.png'),
      require('../assets/factions/humans/units/archer_attack_az135_f01.png'),
      require('../assets/factions/humans/units/archer_attack_az135_f02.png'),
    ],
    az225: [
      require('../assets/factions/humans/units/archer_attack_az225_f00.png'),
      require('../assets/factions/humans/units/archer_attack_az225_f01.png'),
      require('../assets/factions/humans/units/archer_attack_az225_f02.png'),
    ],
    az315: [
      require('../assets/factions/humans/units/archer_attack_az315_f00.png'),
      require('../assets/factions/humans/units/archer_attack_az315_f01.png'),
      require('../assets/factions/humans/units/archer_attack_az315_f02.png'),
    ],
  },
} as const;

/**
 * MILIZIONÄR (2026-12-21), Anime-Look, alle drei Zustände als Clips aus
 * design/blender/_scripts/militia_export_clips.py: idle = 1 Frame (Wache),
 * walk = 10 Frames (Laufzyklus auf der Stelle), attack = 3 Schlüsselbilder
 * (Ausholen, Schwung, Schlag) mit Abspielreihenfolge aus dem Manifest. 256px,
 * logische Master-Breite aus dem Manifest im selben Maßstab wie der
 * Bogenschütze. Nach links schauend (az45 unten-links, az225 oben-links) =
 * Spiegelbild der Figur, damit das Schwert wie beim Bogenschützen immer auf
 * der Kameraseite liegt (Licht bleibt oben-links).
 */
const MILITIA_FRAMES = {
  idle: {
    az45: [
      require('../assets/factions/humans/units/militia_idle_az45_f00.png'),
    ],
    az135: [
      require('../assets/factions/humans/units/militia_idle_az135_f00.png'),
    ],
    az225: [
      require('../assets/factions/humans/units/militia_idle_az225_f00.png'),
    ],
    az315: [
      require('../assets/factions/humans/units/militia_idle_az315_f00.png'),
    ],
  },
  walk: {
    az45: [
      require('../assets/factions/humans/units/militia_walk_az45_f00.png'),
      require('../assets/factions/humans/units/militia_walk_az45_f01.png'),
      require('../assets/factions/humans/units/militia_walk_az45_f02.png'),
      require('../assets/factions/humans/units/militia_walk_az45_f03.png'),
      require('../assets/factions/humans/units/militia_walk_az45_f04.png'),
      require('../assets/factions/humans/units/militia_walk_az45_f05.png'),
      require('../assets/factions/humans/units/militia_walk_az45_f06.png'),
      require('../assets/factions/humans/units/militia_walk_az45_f07.png'),
      require('../assets/factions/humans/units/militia_walk_az45_f08.png'),
      require('../assets/factions/humans/units/militia_walk_az45_f09.png'),
    ],
    az135: [
      require('../assets/factions/humans/units/militia_walk_az135_f00.png'),
      require('../assets/factions/humans/units/militia_walk_az135_f01.png'),
      require('../assets/factions/humans/units/militia_walk_az135_f02.png'),
      require('../assets/factions/humans/units/militia_walk_az135_f03.png'),
      require('../assets/factions/humans/units/militia_walk_az135_f04.png'),
      require('../assets/factions/humans/units/militia_walk_az135_f05.png'),
      require('../assets/factions/humans/units/militia_walk_az135_f06.png'),
      require('../assets/factions/humans/units/militia_walk_az135_f07.png'),
      require('../assets/factions/humans/units/militia_walk_az135_f08.png'),
      require('../assets/factions/humans/units/militia_walk_az135_f09.png'),
    ],
    az225: [
      require('../assets/factions/humans/units/militia_walk_az225_f00.png'),
      require('../assets/factions/humans/units/militia_walk_az225_f01.png'),
      require('../assets/factions/humans/units/militia_walk_az225_f02.png'),
      require('../assets/factions/humans/units/militia_walk_az225_f03.png'),
      require('../assets/factions/humans/units/militia_walk_az225_f04.png'),
      require('../assets/factions/humans/units/militia_walk_az225_f05.png'),
      require('../assets/factions/humans/units/militia_walk_az225_f06.png'),
      require('../assets/factions/humans/units/militia_walk_az225_f07.png'),
      require('../assets/factions/humans/units/militia_walk_az225_f08.png'),
      require('../assets/factions/humans/units/militia_walk_az225_f09.png'),
    ],
    az315: [
      require('../assets/factions/humans/units/militia_walk_az315_f00.png'),
      require('../assets/factions/humans/units/militia_walk_az315_f01.png'),
      require('../assets/factions/humans/units/militia_walk_az315_f02.png'),
      require('../assets/factions/humans/units/militia_walk_az315_f03.png'),
      require('../assets/factions/humans/units/militia_walk_az315_f04.png'),
      require('../assets/factions/humans/units/militia_walk_az315_f05.png'),
      require('../assets/factions/humans/units/militia_walk_az315_f06.png'),
      require('../assets/factions/humans/units/militia_walk_az315_f07.png'),
      require('../assets/factions/humans/units/militia_walk_az315_f08.png'),
      require('../assets/factions/humans/units/militia_walk_az315_f09.png'),
    ],
  },
  attack: {
    az45: [
      require('../assets/factions/humans/units/militia_attack_az45_f00.png'),
      require('../assets/factions/humans/units/militia_attack_az45_f01.png'),
      require('../assets/factions/humans/units/militia_attack_az45_f02.png'),
    ],
    az135: [
      require('../assets/factions/humans/units/militia_attack_az135_f00.png'),
      require('../assets/factions/humans/units/militia_attack_az135_f01.png'),
      require('../assets/factions/humans/units/militia_attack_az135_f02.png'),
    ],
    az225: [
      require('../assets/factions/humans/units/militia_attack_az225_f00.png'),
      require('../assets/factions/humans/units/militia_attack_az225_f01.png'),
      require('../assets/factions/humans/units/militia_attack_az225_f02.png'),
    ],
    az315: [
      require('../assets/factions/humans/units/militia_attack_az315_f00.png'),
      require('../assets/factions/humans/units/militia_attack_az315_f01.png'),
      require('../assets/factions/humans/units/militia_attack_az315_f02.png'),
    ],
  },
} as const;

export interface UnitSprite {
  image: SkImage | null;
  /** Verankerungspunkt [x,y] in 0..1 der Sprite-Leinwand (Fußpunkt der Figur). */
  anchor: [number, number];
  /**
   * LOGISCHE Master-Breite für die Größenrechnung (unitDisplayWidth). Die
   * Anzeigegröße leitet sich sonst aus der DATEI-Breite ab — eine in 256px
   * gerenderte Bildfolge käme dann halb so groß auf den Schirm wie die 512px-
   * Standbilder (gemessener Sprung 2x). Der Wert kompensiert BEIDES: die
   * kleinere Datei UND den Bildausschnitt (ortho_scale) des Clips
   * (master = ortho * 512 / 3.10, gleicher Maßstab für alle Einheiten). Fehlt
   * er (Standbilder), gilt die Dateibreite.
   */
  masterWidth?: number;
}

/** Ein Anim-Clip: 1 Frame = Standbild (wie bisher), n Frames = Bildfolge. */
export interface UnitClip {
  frames: UnitSprite[];
  fps: number;
  /** Bilder in Abspielreihenfolge ohne Lücken (noch nicht geladene = erstes geladenes); leer = nichts geladen. */
  images: SkImage[];
}

export type UnitPoseClips = Record<UnitVisualState, Record<UnitFacing, UnitClip>>;

export interface HumanUnitSprites {
  /** Pro unit_type ein Facing-Set (nur Typen mit echten Sprites: archer, militia). */
  poses: Record<string, UnitPoseClips>;
}

/** Anker aus dem Manifest (unit_poses); Fallback unten-mitte, falls nicht gepflegt. */
function poseAnchor(type: string, state: UnitVisualState, facing: UnitFacing): [number, number] {
  const entry = manifest.unit_poses?.[type]?.[state]?.[facing];
  // Bildfolgen bringen ihren eigenen Anker mit (anderer Kamera-Fit als das Standbild).
  const a = entry?.frames?.anchor ?? entry?.anchor;
  return Array.isArray(a) && a.length === 2 ? [a[0]!, a[1]!] : [0.5, 1.0];
}

function clipMaster(type: string, state: UnitVisualState, facing: UnitFacing): number | undefined {
  return manifest.unit_poses?.[type]?.[state]?.[facing]?.frames?.master;
}

function clipFps(type: string, state: UnitVisualState, facing: UnitFacing): number {
  const f = manifest.unit_poses?.[type]?.[state]?.[facing]?.frames?.fps;
  return typeof f === 'number' && f > 0 ? f : DEFAULT_CLIP_FPS;
}

const UNIT_FRAMES: Record<string, Record<UnitVisualState, Record<UnitFacing, readonly number[]>>> = {
  archer: ARCHER_FRAMES,
  militia: MILITIA_FRAMES,
};
/** Alle Einheiten-Bilder in fester Reihenfolge. */
const UNIT_SOURCES: readonly number[] = Object.values(UNIT_FRAMES).flatMap((states) =>
  Object.values(states).flatMap((facings) => Object.values(facings).flat()),
);

/** Lädt die Einheiten-Bilder vorab, damit der Kampf fertig bebildert startet. */
export function preloadHumanUnitSprites(): void {
  void preloadImages(UNIT_SOURCES);
}

/** Referenzstabil: die Tabelle entsteht einmal ohne und einmal mit allen Bildern. */
export function useHumanUnitSprites(): HumanUnitSprites {
  const loaded = useImages(UNIT_SOURCES);
  return useMemo(() => {
    const bySource = new Map(UNIT_SOURCES.map((source, i) => [source, loaded[i] ?? null]));
    const clip = (type: string, state: UnitVisualState, facing: UnitFacing): UnitClip => {
      const masterWidth = clipMaster(type, state, facing);
      const anchor = poseAnchor(type, state, facing);
      const unique = UNIT_FRAMES[type]![state][facing].map((source) => ({ image: bySource.get(source) ?? null, anchor, masterWidth }));
      // Halten = denselben Frame wiederholen: die Reihenfolge verweist nur auf die
      // eindeutigen Bilder. Ohne Angabe im Manifest: jeder Frame einmal.
      const order = clipSequence(manifest.unit_poses?.[type]?.[state]?.[facing]?.frames?.sequence, unique.length);
      const frames = order.map((i) => unique[i]!);
      const first = frames.find((f) => f.image)?.image;
      return {
        frames,
        fps: clipFps(type, state, facing),
        images: first ? frames.map((f) => f.image ?? first) : [],
      };
    };
    const facings = (type: string, state: UnitVisualState): Record<UnitFacing, UnitClip> => ({
      az45: clip(type, state, 'az45'),
      az135: clip(type, state, 'az135'),
      az225: clip(type, state, 'az225'),
      az315: clip(type, state, 'az315'),
    });
    const poses: HumanUnitSprites['poses'] = {};
    for (const type of Object.keys(UNIT_FRAMES)) {
      poses[type] = { idle: facings(type, 'idle'), walk: facings(type, 'walk'), attack: facings(type, 'attack') };
    }
    return { poses };
  }, [loaded]);
}

/**
 * Wählt den Clip nach Typ + Anim-Zustand + Blickrichtung (1 Bild = Standbild).
 * Welches Bild gerade dran ist, rechnet der Kampf auf dem UI-Thread aus der Uhr
 * (feste Bildrate, Modulo = nahtlose Schleife). Typ ohne Sprites oder noch nichts
 * geladen → null, der Renderer nutzt dann den Vektor-Fallback.
 */
export function selectUnitClip(
  sprites: HumanUnitSprites,
  type: string,
  state: UnitVisualState,
  facing: UnitFacing,
): UnitClip | null {
  const pose = sprites.poses[type];
  if (!pose) return null;
  const clip = pose[state]?.[facing] ?? pose.idle.az315;
  return clip.images.length > 0 ? clip : null;
}
