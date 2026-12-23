import React, { useEffect, useRef } from 'react';
import { ActivityIndicator, Animated, Easing, Pressable, StyleSheet, View, useWindowDimensions, type StyleProp, type ViewStyle } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { useAppStore } from '../../store';
import { colors, gradient, motion, radius, shadows, space } from '../../theme';
import { Icon, type IconName } from './Icon';
import { JuicyButton } from './JuicyButton';
import { Txt } from './Txt';
import { useBack } from './useBack';

/** Karte auf Pergament: ein Eintrag oder eine zusammengehoerige Gruppe. */
export function Card({ children, style, tone = 'plain' }: { children: React.ReactNode; style?: StyleProp<ViewStyle>; tone?: 'plain' | 'gold' | 'dim' }): React.ReactElement {
  return <View style={[styles.card, tone === 'gold' && styles.cardGold, tone === 'dim' && styles.cardDim, style]}>{children}</View>;
}

/** Zwischenueberschrift. */
export function SectionTitle({ children, icon, tone = 'white' }: { children: React.ReactNode; icon?: IconName; tone?: 'white' | 'ink' }): React.ReactElement {
  return (
    <View style={styles.section}>
      {icon ? <Icon name={icon} size={24} /> : null}
      <Txt v="heading" tone={tone} edge={tone === 'white'}>{children}</Txt>
    </View>
  );
}

/** Leerer Zustand mit Symbol und einem Satz, was zu tun ist. */
export function Empty({ icon, children, dark }: { icon: IconName; children: React.ReactNode; dark?: boolean }): React.ReactElement {
  return (
    <View style={styles.empty}>
      <Icon name={icon} size={64} />
      <Txt tone={dark ? 'white' : 'soft'} center>{children}</Txt>
    </View>
  );
}

export function Loading({ children }: { children?: React.ReactNode }): React.ReactElement {
  return (
    <View style={styles.empty}>
      <ActivityIndicator size="large" color={colors.gold} />
      <Txt tone="white" center>{children ?? 'Lade …'}</Txt>
    </View>
  );
}

/** Fehlermeldung; Tippen schliesst sie. */
export function ErrorBar({ message, onClose, style }: { message: string | null | undefined; onClose: () => void; style?: StyleProp<ViewStyle> }): React.ReactElement | null {
  if (!message) return null;
  return (
    <Pressable onPress={onClose} style={[styles.error, style]} accessibilityRole="alert" accessibilityLabel={`${message}. Tippen zum Schließen.`}>
      <Txt v="label" tone="white" style={styles.errorText}>{message}</Txt>
      <Icon name="kreuz" size={18} />
    </Pressable>
  );
}

/** Roter Schliessen-Knopf in der Ecke. */
export function CloseButton({ onPress }: { onPress: () => void }): React.ReactElement {
  return (
    <JuicyButton onPress={onPress} hitSlop={10} accessibilityRole="button" accessibilityLabel="Schließen" style={styles.close}>
      <Icon name="kreuz" size={22} />
    </JuicyButton>
  );
}

interface SheetProps {
  title: string;
  icon?: IconName;
  /** Rechts in der Kopfzeile, vor dem Schliessen-Knopf. */
  right?: React.ReactNode;
  onClose: () => void;
  /** Hoechste Hoehe als Anteil des Bildschirms. */
  maxHeight?: number;
  children: React.ReactNode;
}

/** Fenster von unten ueber der Karte: blaue Kopfzeile, Inhalt auf Pergament. */
export function Sheet({ title, icon, right, onClose, maxHeight = 0.82, children }: SheetProps): React.ReactElement {
  const reduce = useAppStore((s) => s.reduceEffects);
  const insets = useSafeAreaInsets();
  const { height } = useWindowDimensions();
  const y = useRef(new Animated.Value(reduce ? 0 : 1)).current;
  useBack(onClose);
  useEffect(() => {
    Animated.timing(y, { toValue: 0, duration: reduce ? 0 : motion.base, easing: Easing.out(Easing.cubic), useNativeDriver: true }).start();
  }, [y, reduce]);
  return (
    <View style={styles.backdrop}>
      <Pressable style={StyleSheet.absoluteFill} onPress={onClose} accessibilityLabel="Fenster schließen" />
      <Animated.View style={[styles.sheet, { maxHeight: height * maxHeight, transform: [{ translateY: Animated.multiply(y, 420) }] }]}>
        <View style={styles.sheetHead}>
          {icon ? <Icon name={icon} size={34} /> : null}
          <Txt v="title" tone="white" edge numberOfLines={1} style={styles.sheetTitle}>{title}</Txt>
          {right}
          <CloseButton onPress={onClose} />
        </View>
        <View style={[styles.sheetBody, { paddingBottom: insets.bottom }]}>{children}</View>
      </Animated.View>
    </View>
  );
}

const styles = StyleSheet.create({
  card: {
    backgroundColor: colors.card,
    borderRadius: radius.lg,
    borderCurve: 'continuous',
    borderWidth: 1.5,
    borderColor: colors.line,
    padding: space.md,
    gap: space.sm,
    boxShadow: shadows.card,
  },
  cardGold: { borderColor: colors.gold, borderWidth: 2.5, backgroundColor: '#FFF3CF' },
  cardDim: { backgroundColor: colors.cardDim },
  section: { flexDirection: 'row', alignItems: 'center', gap: 6, marginTop: space.xs },
  empty: { alignItems: 'center', justifyContent: 'center', gap: space.md, padding: space.xl },
  error: { flexDirection: 'row', alignItems: 'center', gap: space.sm, backgroundColor: colors.bad, borderRadius: radius.md, borderWidth: 1.5, borderColor: '#84201F', paddingVertical: 10, paddingHorizontal: space.md },
  errorText: { flex: 1 },
  close: {
    width: 40,
    height: 40,
    borderRadius: radius.md,
    alignItems: 'center',
    justifyContent: 'center',
    backgroundColor: '#CF3B36',
    backgroundImage: gradient('#F47A6B', '#CF3B36'),
    borderWidth: 1.5,
    borderBottomWidth: 4,
    borderColor: '#84201F',
  },
  backdrop: { ...StyleSheet.absoluteFill, justifyContent: 'flex-end', backgroundColor: colors.scrim, zIndex: 20 },
  sheet: { flexShrink: 1, borderTopLeftRadius: radius.xl, borderTopRightRadius: radius.xl, overflow: 'hidden', backgroundColor: colors.paper },
  sheetHead: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: space.sm,
    paddingHorizontal: space.md,
    paddingVertical: 10,
    backgroundColor: colors.royal,
    backgroundImage: gradient('#3B77CF', '#24528F'),
    borderBottomWidth: 3,
    borderBottomColor: colors.gold,
  },
  sheetTitle: { flex: 1 },
  sheetBody: { flexShrink: 1 },
});
