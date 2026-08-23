import { useImage, type SkImage } from '@shopify/react-native-skia';
import type { UnitFacing, UnitVisualState } from '@village-wars/shared';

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
 * Bildrate (Standard 30 fps) in sauberer Schleife; die Frame-Wahl geschieht
 * ausschließlich aus der übergebenen Zeit (kein eigener Timer, kein State).
 *
 * RN `require()` braucht statische String-Literale → alle PNGs stehen als feste
 * Literale in ARCHER_POSES / WALK_AZ45_FRAMES; die `useImage`-Hooks laufen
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
        { file: string; anchor?: number[]; frames?: { count: number; fps?: number; anchor?: number[] } }
      >
    >
  >;
};

/** Standard-Bildrate für Bildfolgen, wenn das Manifest nichts anderes sagt. */
export const DEFAULT_CLIP_FPS = 30;

// Facing-PNGs (statische require-Literale). idle/attack unverändert freigegeben;
// walk = Arm-Fix v04 (rechte Armlänge an idle angeglichen).
const ARCHER_POSES = {
  idle: {
    az45: require('../assets/factions/humans/units/archer_idle_az45.png'),
    az135: require('../assets/factions/humans/units/archer_idle_az135.png'),
    az225: require('../assets/factions/humans/units/archer_idle_az225.png'),
    az315: require('../assets/factions/humans/units/archer_idle_az315.png'),
  },
  walk: {
    az45: require('../assets/factions/humans/units/archer_walk_az45.png'),
    az135: require('../assets/factions/humans/units/archer_walk_az135.png'),
    az225: require('../assets/factions/humans/units/archer_walk_az225.png'),
    az315: require('../assets/factions/humans/units/archer_walk_az315.png'),
  },
  attack: {
    az45: require('../assets/factions/humans/units/archer_attack_az45.png'),
    az135: require('../assets/factions/humans/units/archer_attack_az135.png'),
    az225: require('../assets/factions/humans/units/archer_attack_az225.png'),
    az315: require('../assets/factions/humans/units/archer_attack_az315.png'),
  },
} as const;

/**
 * ZWISCHENSTAND (Vergleichstest experiment/mixamo-compare): NUR walk/az45 hat
 * eine echte Bildfolge — 31 Frames aus dem Mixamo-Laufzyklus (Bogen am Rücken),
 * 30 fps, letzter Frame des 32er-Zyklus weggelassen → nahtlose Schleife. Die
 * übrigen Richtungen bleiben bewusst beim Standbild.
 * Länge ist KONSTANT (Hook-Anzahl!) — nie dynamisch ableiten.
 */
const WALK_AZ45_FRAMES = [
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
  require('../assets/factions/humans/units/archer_walk_az45_f10.png'),
  require('../assets/factions/humans/units/archer_walk_az45_f11.png'),
  require('../assets/factions/humans/units/archer_walk_az45_f12.png'),
  require('../assets/factions/humans/units/archer_walk_az45_f13.png'),
  require('../assets/factions/humans/units/archer_walk_az45_f14.png'),
  require('../assets/factions/humans/units/archer_walk_az45_f15.png'),
  require('../assets/factions/humans/units/archer_walk_az45_f16.png'),
  require('../assets/factions/humans/units/archer_walk_az45_f17.png'),
  require('../assets/factions/humans/units/archer_walk_az45_f18.png'),
  require('../assets/factions/humans/units/archer_walk_az45_f19.png'),
  require('../assets/factions/humans/units/archer_walk_az45_f20.png'),
  require('../assets/factions/humans/units/archer_walk_az45_f21.png'),
  require('../assets/factions/humans/units/archer_walk_az45_f22.png'),
  require('../assets/factions/humans/units/archer_walk_az45_f23.png'),
  require('../assets/factions/humans/units/archer_walk_az45_f24.png'),
  require('../assets/factions/humans/units/archer_walk_az45_f25.png'),
  require('../assets/factions/humans/units/archer_walk_az45_f26.png'),
  require('../assets/factions/humans/units/archer_walk_az45_f27.png'),
  require('../assets/factions/humans/units/archer_walk_az45_f28.png'),
  require('../assets/factions/humans/units/archer_walk_az45_f29.png'),
  require('../assets/factions/humans/units/archer_walk_az45_f30.png'),
] as const;

export interface UnitSprite {
  image: SkImage | null;
  /** Verankerungspunkt [x,y] in 0..1 der Sprite-Leinwand (Fußpunkt der Figur). */
  anchor: [number, number];
}

/** Ein Anim-Clip: 1 Frame = Standbild (wie bisher), n Frames = Bildfolge. */
export interface UnitClip {
  frames: UnitSprite[];
  fps: number;
}

export type UnitPoseClips = Record<UnitVisualState, Record<UnitFacing, UnitClip>>;

export interface HumanUnitSprites {
  /** Pro unit_type ein Facing-Set (nur Typen mit echten Sprites, aktuell archer). */
  poses: Record<string, UnitPoseClips>;
}

/** Anker aus dem Manifest (unit_poses); Fallback unten-mitte, falls nicht gepflegt. */
function poseAnchor(type: string, state: UnitVisualState, facing: UnitFacing): [number, number] {
  const entry = manifest.unit_poses?.[type]?.[state]?.[facing];
  // Bildfolgen bringen ihren eigenen Anker mit (anderer Kamera-Fit als das Standbild).
  const a = entry?.frames?.anchor ?? entry?.anchor;
  return Array.isArray(a) && a.length === 2 ? [a[0]!, a[1]!] : [0.5, 1.0];
}

function clipFps(type: string, state: UnitVisualState, facing: UnitFacing): number {
  const f = manifest.unit_poses?.[type]?.[state]?.[facing]?.frames?.fps;
  return typeof f === 'number' && f > 0 ? f : DEFAULT_CLIP_FPS;
}

export function useHumanUnitSprites(): HumanUnitSprites {
  // 12 Standbild-Hooks (unkonditional, feste Anzahl — RN Hook-Regel).
  const idle45 = useImage(ARCHER_POSES.idle.az45);
  const idle135 = useImage(ARCHER_POSES.idle.az135);
  const idle225 = useImage(ARCHER_POSES.idle.az225);
  const idle315 = useImage(ARCHER_POSES.idle.az315);
  const walk45 = useImage(ARCHER_POSES.walk.az45);
  const walk135 = useImage(ARCHER_POSES.walk.az135);
  const walk225 = useImage(ARCHER_POSES.walk.az225);
  const walk315 = useImage(ARCHER_POSES.walk.az315);
  const attack45 = useImage(ARCHER_POSES.attack.az45);
  const attack135 = useImage(ARCHER_POSES.attack.az135);
  const attack225 = useImage(ARCHER_POSES.attack.az225);
  const attack315 = useImage(ARCHER_POSES.attack.az315);

  // Bildfolge walk/az45: KONSTANTE Länge → immer gleich viele Hooks pro Render.
  // Deshalb ist das map() hier zulässig (die Lint-Regel kann das nicht sehen).
  // eslint-disable-next-line react-hooks/rules-of-hooks
  const walk45Frames = WALK_AZ45_FRAMES.map((src) => useImage(src));

  const sprite = (image: SkImage | null, state: UnitVisualState, facing: UnitFacing): UnitSprite => ({
    image,
    anchor: poseAnchor('archer', state, facing),
  });
  const still = (image: SkImage | null, state: UnitVisualState, facing: UnitFacing): UnitClip => ({
    frames: [sprite(image, state, facing)],
    fps: DEFAULT_CLIP_FPS,
  });

  const archer: UnitPoseClips = {
    idle: {
      az45: still(idle45, 'idle', 'az45'),
      az135: still(idle135, 'idle', 'az135'),
      az225: still(idle225, 'idle', 'az225'),
      az315: still(idle315, 'idle', 'az315'),
    },
    walk: {
      // Bildfolge; solange noch nicht alle Frames geladen sind, greift der
      // Frame-Filter unten auf die bereits vorhandenen zurück.
      az45: {
        frames: walk45Frames.map((img) => sprite(img, 'walk', 'az45')),
        fps: clipFps('archer', 'walk', 'az45'),
      },
      az135: still(walk135, 'walk', 'az135'),
      az225: still(walk225, 'walk', 'az225'),
      az315: still(walk315, 'walk', 'az315'),
    },
    attack: {
      az45: still(attack45, 'attack', 'az45'),
      az135: still(attack135, 'attack', 'az135'),
      az225: still(attack225, 'attack', 'az225'),
      az315: still(attack315, 'attack', 'az315'),
    },
  };

  return { poses: { archer } };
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
