import React from 'react';
import { Pressable, StyleSheet, View } from 'react-native';
import { Circle, Group, Path, vec } from '@shopify/react-native-skia';
import { useDerivedValue, type SharedValue } from 'react-native-reanimated';
import { sel, type AnimValues } from '../../rendering/villageAnim';
import { colors, radius } from '../../theme';
import { Icon } from '../ui/Icon';
import { Txt } from '../ui/Txt';

/**
 * Mystisches Dungeon-Portal als schwebendes Welt-Element am Kartenrand. Erscheint
 * nur, wenn der Dungeon geöffnet ist (Wochenend-Phase); ein Tap öffnet den
 * Dungeon-Screen. Gezeichnet wird es von der Dorfkarte mit (PortalArt, gleiche
 * UI-Thread-Uhr) — ein eigener Canvas würde die ganze Oberfläche bei jedem Bild
 * ein zweites Mal ausgeben. Vertikale Ellipsen werden über einen skalierten Group
 * aus Kreisen gebaut (kein `Oval` nötig).
 */
interface Props {
  onPress: () => void;
  /** Abstand vom oberen Rand (unter der Bedienung), wie bei PortalArt. */
  top: number;
}

export const PORTAL_W = 116;
const H = 150;
const CX = PORTAL_W / 2;
const CY = 64;
const SQUASH = 0.64; // horizontale Stauchung → aufrechtes Portal
const SPARKS = [0, 1, 2, 3, 4];
// Iso-Steinplattform unter dem Portal.
const PLATFORM = `M ${CX} ${CY + 30} L ${CX + 30} ${CY + 46} L ${CX} ${CY + 62} L ${CX - 30} ${CY + 46} Z`;

/** Zeichnung des Portals (Bildschirmraum der Dorfkarte) mit Pulsieren und Wirbel. */
export function PortalArt({ x, y, clock }: { x: number; y: number; clock: SharedValue<number> }): React.ReactElement {
  const v = useDerivedValue<AnimValues>(() => {
    const phase = clock.value / 500;
    const pulse = 0.5 + 0.5 * Math.sin(phase);
    const o: AnimValues = { glow: 0.14 + 0.16 * pulse, ring: 0.5 + 0.35 * pulse, spark: 0.55 + 0.35 * pulse, top: 2 + pulse * 2 };
    for (let i = 0; i < 5; i++) {
      const a = phase * 1.7 + (i * Math.PI * 2) / 5;
      const rr = 8 + i * 4;
      o[`x${i}`] = CX + Math.cos(a) * rr;
      o[`y${i}`] = CY + Math.sin(a) * rr;
    }
    return o;
  });
  return (
    <Group transform={[{ translateX: x }, { translateY: y }]}>
      {/* Plattform */}
      <Path path={PLATFORM} color="#241f3a" />
      <Path path={PLATFORM} style="stroke" color="#4a3f6b" strokeWidth={2} />
      {/* Portal-Ringe als gestauchte Kreise (vertikale Ellipsen) */}
      <Group transform={[{ scaleX: SQUASH }]} origin={vec(CX, CY)}>
        <Circle cx={CX} cy={CY} r={48} color="#aa44ff" opacity={sel<number>(v, 'glow')} />
        <Circle cx={CX} cy={CY} r={40} color="#00ccff" opacity={sel<number>(v, 'ring')} />
        <Circle cx={CX} cy={CY} r={35} color="rgba(140,60,230,0.9)" />
        <Circle cx={CX} cy={CY} r={28} color="#160a2c" />
        {/* Wirbel-Funken (werden mitgestaucht → elliptische Bahn) */}
        {SPARKS.map((i) => (
          <Circle key={i} cx={sel<number>(v, `x${i}`)} cy={sel<number>(v, `y${i}`)} r={2.2 + (i % 2)} color="#00e5ff" opacity={sel<number>(v, 'spark')} />
        ))}
      </Group>
      {/* Funke oben */}
      <Circle cx={CX} cy={CY - 32} r={sel<number>(v, 'top')} color="#dcc4ff" />
    </Group>
  );
}

/** Tippfläche und Beschriftung über der gezeichneten Portal-Stelle. */
export function DungeonPortal({ onPress, top }: Props): React.ReactElement {
  return (
    <Pressable onPress={onPress} style={[styles.wrap, { top }]} hitSlop={10} accessibilityRole="button" accessibilityLabel="Dungeon öffnen">
      <View style={styles.art} />
      <View style={styles.label}>
        <Icon name="dungeon" size={18} />
        <Txt v="label" tone="white" edge>Dungeon</Txt>
      </View>
    </Pressable>
  );
}

const styles = StyleSheet.create({
  wrap: {
    position: 'absolute',
    alignSelf: 'center',
    alignItems: 'center',
    zIndex: 5,
  },
  art: { width: PORTAL_W, height: H },
  label: {
    marginTop: -28, flexDirection: 'row', alignItems: 'center', gap: 4, paddingHorizontal: 10, paddingVertical: 3,
    borderRadius: radius.full, backgroundColor: colors.purple, borderWidth: 1.5, borderColor: '#C9B2FF',
  },
});
