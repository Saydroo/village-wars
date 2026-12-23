import React, { useEffect, useRef } from 'react';
import { Animated, Easing, Image, StyleSheet, View, useWindowDimensions, type TextStyle } from 'react-native';
import { SCENE } from '../battle/sceneSources';
import { colors } from '../../theme';
import { TITLE_ART } from './headerSources';
import { Txt } from './Txt';

/** Titelbild ueber den ganzen Bildschirm: Anmeldung, Laden, keine Verbindung. */
export function TitleScene({ children }: { children?: React.ReactNode }): React.ReactElement {
  const { width, height } = useWindowDimensions();
  return (
    <View style={styles.page}>
      {/* Oben verankert, damit Schriftzug und Insel auf jedem Seitenverhaeltnis zusammenpassen. */}
      <Image source={TITLE_ART} style={{ position: 'absolute', top: 0, alignSelf: 'center', width: Math.max(width, (height * 1080) / 2400), height: Math.max(height, (width * 2400) / 1080) }} resizeMode="cover" fadeDuration={0} accessible={false} />
      {children}
    </View>
  );
}

const RING = Array.from({ length: 12 }, (_, i) => [Math.cos((i * Math.PI) / 6), Math.sin((i * Math.PI) / 6)] as const);

/** Schrift mit kraeftigem Rand: Android kann Text nicht umranden, deshalb liegen dunkle Kopien im Kreis darunter. */
function Outlined({ text, size, color, edge }: { text: string; size: number; color: string; edge: number }): React.ReactElement {
  const font: TextStyle = { fontSize: size, lineHeight: size * 1.16, paddingHorizontal: edge * 2 };
  return (
    <View>
      {RING.map(([x, y], i) => (
        <Txt key={i} v="display" style={[font, styles.copy, { color: colors.night, transform: [{ translateX: x * edge }, { translateY: y * edge + edge * 0.7 }] }]}>{text}</Txt>
      ))}
      <Txt v="display" style={[font, { color }]}>{text}</Txt>
    </View>
  );
}

/** Schriftzug des Spiels mit gekreuzten Schwertern; faellt beim Oeffnen einmal ins Bild. */
export function Logo({ size = 1, still }: { size?: number; still?: boolean }): React.ReactElement {
  const v = useRef(new Animated.Value(still ? 1 : 0)).current;
  useEffect(() => {
    if (!still) Animated.timing(v, { toValue: 1, duration: 620, easing: Easing.out(Easing.back(1.8)), useNativeDriver: true }).start();
  }, [v, still]);
  const w = 200 * size;
  return (
    <Animated.View
      style={[styles.logo, { opacity: v.interpolate({ inputRange: [0, 0.4], outputRange: [0, 1], extrapolate: 'clamp' }), transform: [{ scale: v.interpolate({ inputRange: [0, 1], outputRange: [1.5, 1] }) }] }]}
      accessible accessibilityRole="header" accessibilityLabel="Village Wars"
    >
      <Image source={SCENE.schwerter.src} style={{ position: 'absolute', width: w, height: (w * SCENE.schwerter.h) / SCENE.schwerter.w, top: -14 * size }} fadeDuration={0} accessible={false} />
      <Outlined text="Village" size={58 * size} color="#FFFFFF" edge={4 * size} />
      <View style={{ marginTop: -20 * size }}><Outlined text="Wars" size={82 * size} color={colors.gold} edge={5 * size} /></View>
    </Animated.View>
  );
}

const styles = StyleSheet.create({
  page: { flex: 1, backgroundColor: '#2F78DC', overflow: 'hidden' },
  copy: { position: 'absolute', left: 0, top: 0 },
  logo: { alignItems: 'center' },
});
