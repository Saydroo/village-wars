import React, { useEffect, useMemo, useRef } from 'react';
import { Animated, Easing, Image, StyleSheet, View } from 'react-native';
import { colors } from '../../theme';
import { DECOR } from './headerSources';

/** Strahlenkranz, der sich langsam hinter einer Belohnung dreht. `still` = ohne Bewegung. */
export function Rays({ size, still }: { size: number; still: boolean }): React.ReactElement {
  const turn = useRef(new Animated.Value(0)).current;
  useEffect(() => {
    if (still) return;
    const loop = Animated.loop(Animated.timing(turn, { toValue: 1, duration: 26000, easing: Easing.linear, useNativeDriver: true }));
    loop.start();
    return () => loop.stop();
  }, [turn, still]);
  return (
    <Animated.View pointerEvents="none" style={[styles.center, { transform: [{ rotate: turn.interpolate({ inputRange: [0, 1], outputRange: ['0deg', '360deg'] }) }] }]}>
      <Image source={DECOR.strahlen.src} style={{ width: size, height: size }} fadeDuration={0} accessible={false} />
    </Animated.View>
  );
}

const PAPER = [colors.gold, '#6EA8F5', '#7ED957', '#F47A6B', '#BFA0FF', '#FFFFFF'];

/** Einmaliger Konfetti-Regen von oben; danach steht nichts mehr auf dem Bildschirm. */
export function Confetti({ width, height, count = 26 }: { width: number; height: number; count?: number }): React.ReactElement {
  const t = useRef(new Animated.Value(0)).current;
  const pieces = useMemo(() => Array.from({ length: count }, (_, i) => {
    // Gleichmaessig verteilt, aber ohne sichtbares Raster (goldener Schnitt statt Zufall).
    const a = (i * 0.618034) % 1;
    const b = (i * 0.754878) % 1;
    return { x: a * width, start: b * 0.32, drift: (b - 0.5) * 120, spin: 360 + a * 900, wide: 7 + a * 6, tall: 10 + b * 7, color: PAPER[i % PAPER.length]! };
  }), [count, width]);
  useEffect(() => {
    Animated.timing(t, { toValue: 1, duration: 3200, easing: Easing.linear, useNativeDriver: true }).start();
  }, [t]);
  return (
    <View pointerEvents="none" style={StyleSheet.absoluteFill}>
      {pieces.map((p, i) => {
        const at = (from: number, to: number) => t.interpolate({ inputRange: [p.start, p.start + 0.68], outputRange: [from, to], extrapolate: 'clamp' });
        return (
          <Animated.View
            key={i}
            style={[styles.piece, {
              left: p.x, width: p.wide, height: p.tall, backgroundColor: p.color,
              transform: [{ translateY: at(-40, height + 40) }, { translateX: at(0, p.drift) }, { rotateZ: t.interpolate({ inputRange: [0, 1], outputRange: ['0deg', `${p.spin}deg`] }) }, { rotateX: t.interpolate({ inputRange: [0, 1], outputRange: ['0deg', `${p.spin * 1.7}deg`] }) }],
            }]}
          />
        );
      })}
    </View>
  );
}

const styles = StyleSheet.create({
  center: { position: 'absolute', alignSelf: 'center' },
  piece: { position: 'absolute', top: 0, borderRadius: 2 },
});
