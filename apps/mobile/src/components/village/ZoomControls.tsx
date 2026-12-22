import React, { useSyncExternalStore } from 'react';
import { Pressable, StyleSheet, Text, View } from 'react-native';
import type { WorldCamera } from '../../rendering/useWorldCamera';

/** Zoomänderung je Tipp auf + oder −. */
const STEP = 1.35;
const EPS = 0.01;

interface Props {
  camera: WorldCamera;
  minZoom: number;
  maxZoom: number;
  /** Zoom, bei dem das ganze Dorf ins Bild passt. */
  overviewZoom: number;
  onOverview: () => void;
  onHome: () => void;
}

/**
 * Zoom-Knöpfe der Dorfkarte. Hängt am Kamera-Abo und rendert nur dann neu, wenn
 * sich ein Knopfzustand ändert (Grenze erreicht, Übersicht aktiv), nicht bei
 * jeder Kamerabewegung.
 */
export function ZoomControls({ camera, minZoom, maxZoom, overviewZoom, onOverview, onHome }: Props): React.ReactElement {
  const state = useSyncExternalStore(camera.subscribe, () => {
    const z = camera.getTransform().zoom;
    return `${z >= maxZoom - EPS ? 1 : 0}${z <= minZoom + EPS ? 1 : 0}${z <= overviewZoom + EPS ? 1 : 0}`;
  });
  const atMax = state[0] === '1';
  const atMin = state[1] === '1';
  const overview = state[2] === '1';
  return (
    <View style={styles.wrap} pointerEvents="box-none">
      <ZoomButton label="+" hint="Näher heran" disabled={atMax} onPress={() => camera.zoomBy(STEP)} />
      <ZoomButton label="−" hint="Weiter heraus" disabled={atMin} onPress={() => camera.zoomBy(1 / STEP)} />
      <ZoomButton
        label={overview ? '🏠' : '🗺️'}
        hint={overview ? 'Zum Rathaus' : 'Ganzes Dorf zeigen'}
        emoji
        onPress={overview ? onHome : onOverview}
      />
    </View>
  );
}

function ZoomButton({ label, hint, disabled = false, emoji = false, onPress }: {
  label: string;
  hint: string;
  disabled?: boolean;
  emoji?: boolean;
  onPress: () => void;
}): React.ReactElement {
  return (
    <Pressable
      onPress={onPress}
      disabled={disabled}
      accessibilityRole="button"
      accessibilityLabel={hint}
      accessibilityState={{ disabled }}
      style={({ pressed }) => [styles.btn, pressed && styles.pressed, disabled && styles.disabled]}
    >
      <Text style={emoji ? styles.emoji : styles.sign}>{label}</Text>
    </Pressable>
  );
}

const styles = StyleSheet.create({
  wrap: { position: 'absolute', right: 10, bottom: 12, gap: 8, zIndex: 4 },
  btn: {
    width: 44,
    height: 44,
    borderRadius: 12,
    backgroundColor: 'rgba(33,38,45,0.88)',
    borderWidth: 1,
    borderColor: '#30363d',
    alignItems: 'center',
    justifyContent: 'center',
  },
  pressed: { backgroundColor: '#30363d', transform: [{ scale: 0.94 }] },
  disabled: { opacity: 0.4 },
  sign: { color: '#c9d1d9', fontSize: 24, lineHeight: 28, fontWeight: '800' },
  emoji: { fontSize: 19 },
});
