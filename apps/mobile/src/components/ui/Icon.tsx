import React from 'react';
import { Image, type ImageStyle, type StyleProp } from 'react-native';
import { ICONS, type IconName } from './iconSources';
import { PORTRAITS } from './portraitSources';

export type { IconName } from './iconSources';

interface Props {
  name: IconName;
  size?: number;
  style?: StyleProp<ImageStyle>;
}

/** Eigenes Symbol im Look des Spiels (design/blender/_scripts/ui_symbole.py). */
export function Icon({ name, size = 24, style }: Props): React.ReactElement {
  return <Image source={ICONS[name]} style={[{ width: size, height: size }, style]} resizeMode="contain" fadeDuration={0} accessible={false} />;
}

/** Symbole, die der Server als Emoji schickt (Erfolge, Quests, Erste Schritte, Events). */
const EMOJI: Record<string, IconName> = {
  '🏆': 'rangliste', '🏛': 'haus', '⚔': 'angriff', '🔥': 'event', '🗝': 'dungeon', '🏰': 'clan', '🧱': 'mauer',
  '🏗': 'bauen', '🪖': 'held', '🔬': 'labor', '👋': 'schritte', '❄': 'schnee',
};
export const iconFromEmoji = (emoji: string | undefined, fallback: IconName = 'stern'): IconName =>
  EMOJI[(emoji ?? '').replace(/\uFE0F/g, '')] ?? fallback;

/** Symbol einer Waffengattung fuer Einheiten ohne eigene Grafik. */
export function roleIcon(role: string | undefined): IconName {
  const r = role ?? '';
  if (r.startsWith('siege')) return 'katapult';
  if (r.startsWith('magic')) return 'zauberstab';
  if (r.startsWith('support')) return 'herz';
  if (r.startsWith('cavalry')) return 'hufeisen';
  if (r.startsWith('special')) return 'karte';
  if (/splash|heavy|fire/.test(r) && r.startsWith('ranged')) return 'zerstoerung';
  if (r.startsWith('ranged')) return 'bogen';
  if (r.includes('tank')) return 'armee';
  if (/aggressive|berserker|cannon/.test(r)) return 'axt';
  return 'schwert';
}

/** Anzeigename einer Waffengattung. */
export function roleLabel(role: string | undefined): string {
  const r = role ?? '';
  if (r.startsWith('siege')) return 'Belagerung';
  if (r.startsWith('magic')) return 'Magie';
  if (r.startsWith('support')) return 'Unterstützung';
  if (r.startsWith('cavalry')) return 'Reiterei';
  if (r.startsWith('special')) return 'Spezial';
  if (r.startsWith('ranged')) return 'Fernkampf';
  if (r.includes('tank')) return 'Schutz';
  return 'Nahkampf';
}

/** Ersatzbild fuer Gebaeude ohne eigene Grafik (Spezialgebaeude der anderen Fraktionen). */
export function BuildingPicture({ type, level, size = 72, dim }: { type: string; level: number; size?: number; dim?: boolean }): React.ReactElement {
  const src = PORTRAITS[`${type}_${Math.min(10, Math.max(1, level))}`];
  return src ? (
    <Image source={src} style={{ width: size, height: size, opacity: dim ? 0.45 : 1 }} resizeMode="contain" fadeDuration={0} accessible={false} />
  ) : (
    <Icon name="haus" size={size * 0.8} style={{ margin: size * 0.1, opacity: dim ? 0.45 : 1 }} />
  );
}

/** Brustbild der Einheit; ohne eigene Grafik das Symbol ihrer Waffengattung. */
export function UnitPicture({ type, role, size = 56, dim }: { type: string; role?: string; size?: number; dim?: boolean }): React.ReactElement {
  const src = PORTRAITS[`kopf_${type}`];
  const opacity = dim ? 0.45 : 1;
  return src ? (
    <Image source={src} style={{ width: size, height: size, opacity }} resizeMode="contain" fadeDuration={0} accessible={false} />
  ) : (
    <Icon name={roleIcon(role)} size={size * 0.72} style={{ margin: size * 0.14, opacity }} />
  );
}
