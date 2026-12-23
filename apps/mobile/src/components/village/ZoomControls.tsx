import React, { useSyncExternalStore } from 'react';
import { StyleSheet, View } from 'react-native';
import type { WorldCamera } from '../../rendering/useWorldCamera';
import { gradient, radius, space } from '../../theme';
import { Gloss } from '../ui/Gloss';
import { Icon, type IconName } from '../ui/Icon';
import { JuicyButton } from '../ui/JuicyButton';

/** Zoomänderung je Tipp auf + oder −. */
const STEP = 1.35;
const EPS = 0.01;

interface Props {
  camera: Pick<WorldCamera, 'subscribe' | 'getTransform'> & { zoomBy: (factor: number) => void };
  minZoom: number;
  maxZoom: number;
  /** Zoom, bei dem das ganze Dorf ins Bild passt. */
  overviewZoom: number;
  onOverview: () => void;
  onHome: () => void;
  /** Vorlese-Text des Knopfs, der wieder nah heranfährt. */
  homeHint?: string;
  homeIcon?: IconName;
  /** Abstand vom unteren Rand (Platz für die Bedienung darunter). */
  bottom?: number;
}

/**
 * Zoom-Knöpfe für Dorf und Kampf. Hängt am Kamera-Abo und rendert nur dann neu, wenn
 * sich ein Knopfzustand ändert (Grenze erreicht, Übersicht aktiv), nicht bei
 * jeder Kamerabewegung.
 */
export const ZoomControls = React.memo(function ZoomControls({ camera, minZoom, maxZoom, overviewZoom, onOverview, onHome, homeHint = 'Zum Rathaus', homeIcon = 'haus', bottom = 12 }: Props): React.ReactElement {
  const state = useSyncExternalStore(camera.subscribe, () => {
    const z = camera.getTransform().zoom;
    return `${z >= maxZoom - EPS ? 1 : 0}${z <= minZoom + EPS ? 1 : 0}${z <= overviewZoom + EPS ? 1 : 0}`;
  });
  const atMax = state[0] === '1';
  const atMin = state[1] === '1';
  const overview = state[2] === '1';
  return (
    <View style={[styles.wrap, { bottom }]} pointerEvents="box-none">
      <ZoomButton icon="plus" hint="Näher heran" disabled={atMax} onPress={() => camera.zoomBy(STEP)} />
      <ZoomButton icon="minus" hint="Weiter heraus" disabled={atMin} onPress={() => camera.zoomBy(1 / STEP)} />
      <ZoomButton icon={overview ? homeIcon : 'karte'} hint={overview ? homeHint : 'Ganzes Dorf zeigen'} onPress={overview ? onHome : onOverview} />
    </View>
  );
});

function ZoomButton({ icon, hint, disabled = false, onPress }: { icon: IconName; hint: string; disabled?: boolean; onPress: () => void }): React.ReactElement {
  return (
    <JuicyButton
      onPress={onPress}
      disabled={disabled}
      hitSlop={4}
      accessibilityRole="button"
      accessibilityLabel={hint}
      accessibilityState={{ disabled }}
      style={[styles.btn, disabled && styles.disabled]}
    >
      <Gloss />
      <Icon name={icon} size={icon === 'plus' || icon === 'minus' ? 20 : 30} />
    </JuicyButton>
  );
}

const styles = StyleSheet.create({
  wrap: { position: 'absolute', right: space.sm, gap: space.sm, zIndex: 4 },
  btn: { width: 46, height: 46, borderRadius: radius.md, backgroundColor: '#2F68BE', backgroundImage: gradient('#6EA8F5', '#2F68BE'), borderWidth: 1.5, borderBottomWidth: 4, borderColor: '#0E2450', alignItems: 'center', justifyContent: 'center' },
  disabled: { opacity: 0.45 },
});
