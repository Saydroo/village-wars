import { useImage, type SkImage } from '@shopify/react-native-skia';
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
 * Längen sind KONSTANT (Hook-Anzahl!).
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
 * der Kameraseite liegt (Licht bleibt oben-links). Längen sind KONSTANT
 * (Hook-Anzahl!).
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

export function useHumanUnitSprites(): HumanUnitSprites {
  // Bildfolgen: KONSTANTE Längen → immer gleich viele Hooks pro Render.
  // Deshalb sind die map() hier zulässig (die Lint-Regel kann das nicht sehen).
  /* eslint-disable react-hooks/rules-of-hooks */
  // Bogenschütze: 4 Facings × (1 + 10 + 3) Frames, feste Reihenfolge der Hooks.
  const aIdle45 = ARCHER_FRAMES.idle.az45.map((src) => useImage(src));
  const aIdle135 = ARCHER_FRAMES.idle.az135.map((src) => useImage(src));
  const aIdle225 = ARCHER_FRAMES.idle.az225.map((src) => useImage(src));
  const aIdle315 = ARCHER_FRAMES.idle.az315.map((src) => useImage(src));
  const aWalk45 = ARCHER_FRAMES.walk.az45.map((src) => useImage(src));
  const aWalk135 = ARCHER_FRAMES.walk.az135.map((src) => useImage(src));
  const aWalk225 = ARCHER_FRAMES.walk.az225.map((src) => useImage(src));
  const aWalk315 = ARCHER_FRAMES.walk.az315.map((src) => useImage(src));
  const aAtk45 = ARCHER_FRAMES.attack.az45.map((src) => useImage(src));
  const aAtk135 = ARCHER_FRAMES.attack.az135.map((src) => useImage(src));
  const aAtk225 = ARCHER_FRAMES.attack.az225.map((src) => useImage(src));
  const aAtk315 = ARCHER_FRAMES.attack.az315.map((src) => useImage(src));
  // Milizionär: 4 Facings × (1 + 10 + 3) Frames, feste Reihenfolge der Hooks.
  const mIdle45 = MILITIA_FRAMES.idle.az45.map((src) => useImage(src));
  const mIdle135 = MILITIA_FRAMES.idle.az135.map((src) => useImage(src));
  const mIdle225 = MILITIA_FRAMES.idle.az225.map((src) => useImage(src));
  const mIdle315 = MILITIA_FRAMES.idle.az315.map((src) => useImage(src));
  const mWalk45 = MILITIA_FRAMES.walk.az45.map((src) => useImage(src));
  const mWalk135 = MILITIA_FRAMES.walk.az135.map((src) => useImage(src));
  const mWalk225 = MILITIA_FRAMES.walk.az225.map((src) => useImage(src));
  const mWalk315 = MILITIA_FRAMES.walk.az315.map((src) => useImage(src));
  const mAtk45 = MILITIA_FRAMES.attack.az45.map((src) => useImage(src));
  const mAtk135 = MILITIA_FRAMES.attack.az135.map((src) => useImage(src));
  const mAtk225 = MILITIA_FRAMES.attack.az225.map((src) => useImage(src));
  const mAtk315 = MILITIA_FRAMES.attack.az315.map((src) => useImage(src));
  /* eslint-enable react-hooks/rules-of-hooks */

  const sprite = (type: string, image: SkImage | null, state: UnitVisualState, facing: UnitFacing): UnitSprite => ({
    image,
    anchor: poseAnchor(type, state, facing),
  });
  const clipOf = (type: string, imgs: (SkImage | null)[], state: UnitVisualState, facing: UnitFacing): UnitClip => {
    const masterWidth = clipMaster(type, state, facing);
    const unique = imgs.map((img) => ({ ...sprite(type, img, state, facing), masterWidth }));
    // Halten = denselben Frame wiederholen: die Reihenfolge verweist nur auf die
    // eindeutigen Bilder, es wird also nichts doppelt geladen. Ohne Angabe im
    // Manifest: jeder Frame einmal (walk/idle unverändert).
    const order = clipSequence(manifest.unit_poses?.[type]?.[state]?.[facing]?.frames?.sequence, unique.length);
    return {
      frames: order.map((i) => unique[i]!),
      fps: clipFps(type, state, facing),
    };
  };
  const clip = (imgs: (SkImage | null)[], state: UnitVisualState, facing: UnitFacing): UnitClip =>
    clipOf('archer', imgs, state, facing);
  const mClip = (imgs: (SkImage | null)[], state: UnitVisualState, facing: UnitFacing): UnitClip =>
    clipOf('militia', imgs, state, facing);

  const archer: UnitPoseClips = {
    idle: {
      az45: clip(aIdle45, 'idle', 'az45'),
      az135: clip(aIdle135, 'idle', 'az135'),
      az225: clip(aIdle225, 'idle', 'az225'),
      az315: clip(aIdle315, 'idle', 'az315'),
    },
    walk: {
      az45: clip(aWalk45, 'walk', 'az45'),
      az135: clip(aWalk135, 'walk', 'az135'),
      az225: clip(aWalk225, 'walk', 'az225'),
      az315: clip(aWalk315, 'walk', 'az315'),
    },
    attack: {
      az45: clip(aAtk45, 'attack', 'az45'),
      az135: clip(aAtk135, 'attack', 'az135'),
      az225: clip(aAtk225, 'attack', 'az225'),
      az315: clip(aAtk315, 'attack', 'az315'),
    },
  };

  const militia: UnitPoseClips = {
    idle: {
      az45: mClip(mIdle45, 'idle', 'az45'),
      az135: mClip(mIdle135, 'idle', 'az135'),
      az225: mClip(mIdle225, 'idle', 'az225'),
      az315: mClip(mIdle315, 'idle', 'az315'),
    },
    walk: {
      az45: mClip(mWalk45, 'walk', 'az45'),
      az135: mClip(mWalk135, 'walk', 'az135'),
      az225: mClip(mWalk225, 'walk', 'az225'),
      az315: mClip(mWalk315, 'walk', 'az315'),
    },
    attack: {
      az45: mClip(mAtk45, 'attack', 'az45'),
      az135: mClip(mAtk135, 'attack', 'az135'),
      az225: mClip(mAtk225, 'attack', 'az225'),
      az315: mClip(mAtk315, 'attack', 'az315'),
    },
  };

  return { poses: { archer, militia } };
}

/**
 * Wählt EIN Sprite nach Typ + Anim-Zustand + Blickrichtung.
 *
 * `timeMs` treibt die Bildfolge (Zeit → Frame-Index, feste Bildrate, Modulo =
 * nahtlose Schleife). Für Zustände mit nur EINEM Frame ist der Wert wirkungslos,
 * d. h. Standbilder verhalten sich exakt wie vor der Bildfolgen-Umstellung.
 * Fehlt das Pose-Set (Typ ohne Sprites) → null (Renderer nutzt den Vektor-
 * Fallback). Ein noch nicht geladenes Bild liefert `image=null`, der Renderer
 * fällt dann sauber zurück.
 */
/**
 * Hat diese Kombination eine echte BILDFOLGE (>1 Frame)? Der Kampf-Renderer
 * hält damit seinen Render-Loop nur dann am Laufen, wenn wirklich etwas
 * abgespielt wird — Standbild-Zustände kosten weiterhin keine Frames.
 */
export function hasAnimatedClip(
  sprites: HumanUnitSprites,
  type: string,
  state: UnitVisualState,
  facing: UnitFacing,
): boolean {
  return (sprites.poses[type]?.[state]?.[facing]?.frames.length ?? 0) > 1;
}

export function selectUnitSprite(
  sprites: HumanUnitSprites,
  type: string,
  state: UnitVisualState,
  facing: UnitFacing,
  timeMs = 0,
): UnitSprite | null {
  const pose = sprites.poses[type];
  if (!pose) return null;
  const clip = pose[state]?.[facing] ?? pose.idle.az315;
  const frames = clip.frames;
  if (frames.length === 0) return null;
  if (frames.length === 1) return frames[0]!; // Standbild: Zeit ignorieren
  const idx = Math.floor((timeMs / 1000) * clip.fps) % frames.length;
  const frame = frames[idx]!;
  // Während des asynchronen Ladens kann ein einzelner Frame noch fehlen —
  // dann den ersten bereits geladenen nehmen, statt kurz zu flackern.
  return frame.image ? frame : (frames.find((f) => f.image) ?? frame);
}
