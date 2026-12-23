import React, { useEffect, useMemo, useRef } from 'react';
import { Animated, Easing, Image, StyleSheet, View, useWindowDimensions, type StyleProp, type ViewStyle } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { mapSeasonAt, type MapSeason } from '@village-wars/shared';
import { useAppStore } from '../../store';
import { colors, gradient, radius, space } from '../../theme';
import { Gloss } from './Gloss';
import { HEADERS, PATTERN, type HeaderArt } from './headerSources';
import { Icon, type IconName } from './Icon';
import { JuicyButton } from './JuicyButton';
import { ErrorBar } from './Panel';
import { Ribbon } from './Ribbon';
import { Txt } from './Txt';
import { useBack } from './useBack';

/** Schmale Leiste (ohne Statusleiste) und sichtbares Bild darunter. */
const BAR = 56;
const ART = 136;
/** Das Schriftband haengt halb ueber der Bildkante. */
const RIBBON = 288;

interface Props {
  title: string;
  icon: IconName;
  /** Kopfbild; ohne Bild bleibt es bei der schmalen Leiste. */
  art?: HeaderArt;
  /** Kleine Zeile unter dem Titel. */
  subtitle?: string;
  /** Rechts in der Kopfzeile, z. B. Vorrat. */
  right?: React.ReactNode;
  /** Unter der Kopfzeile, bleibt beim Scrollen stehen (Reiter). */
  top?: React.ReactNode;
  /** Fest am unteren Rand. */
  footer?: React.ReactNode;
  /** Ohne eigenes Scrollen (der Inhalt scrollt selbst); zeigt nur die schmale Leiste. */
  fixed?: boolean;
  contentStyle?: StyleProp<ViewStyle>;
  /** Standard: zurueck ins Dorf. */
  onBack?: () => void;
  children: React.ReactNode;
}

function useSeason(): MapSeason {
  const cfg = useAppStore((s) => s.config?.effects?.map_season);
  return useMemo(() => (cfg ? mapSeasonAt(cfg, new Date()) : 'summer'), [cfg]);
}

/**
 * Rahmen aller Bildschirme: Kopfbild mit Schriftband, das beim Scrollen zur schmalen Leiste wird,
 * gleicher Zurueck-Knopf, gleiche Abstaende.
 */
export function ScreenFrame({ title, icon, art, subtitle, right, top, footer, fixed, contentStyle, onBack, children }: Props): React.ReactElement {
  const insets = useSafeAreaInsets();
  const { width } = useWindowDimensions();
  const setScreen = useAppStore((s) => s.setScreen);
  const error = useAppStore((s) => s.error);
  const reduce = useAppStore((s) => s.reduceEffects);
  const season = useSeason();
  const y = useRef(new Animated.Value(0)).current;
  const enter = useRef(new Animated.Value(reduce ? 1 : 0)).current;
  const back = onBack ?? (() => setScreen('village'));
  useBack(back);
  useEffect(() => {
    if (!reduce) Animated.timing(enter, { toValue: 1, duration: 420, easing: Easing.out(Easing.back(1.4)), useNativeDriver: true }).start();
  }, [enter, reduce]);

  const hero = art !== undefined && !fixed;
  // Der Inhalt beginnt nach dem Wechsel (Clan: Chat und zurueck) wieder oben.
  useEffect(() => y.setValue(0), [hero, y]);
  const bar = insets.top + BAR;
  const heroH = bar + ART;
  const shown = hero ? y.interpolate({ inputRange: [ART - 70, ART - 20], outputRange: [0, 1], extrapolate: 'clamp' }) : 1;

  return (
    <View style={styles.page}>
      <Image source={PATTERN} resizeMode="repeat" style={[StyleSheet.absoluteFill, styles.pattern]} fadeDuration={0} accessible={false} />
      {hero ? (
        <Animated.View pointerEvents="none" style={[styles.hero, { height: heroH, transform: [{ translateY: y.interpolate({ inputRange: [0, heroH], outputRange: [0, -heroH], extrapolate: 'clamp' }) }] }]}>
          <Animated.Image
            source={HEADERS[art][season]}
            resizeMode="cover"
            fadeDuration={120}
            style={{
              width, height: heroH,
              transform: [
                { translateY: y.interpolate({ inputRange: [0, heroH], outputRange: [0, heroH * 0.45], extrapolate: 'clamp' }) },
                { scale: enter.interpolate({ inputRange: [0, 1], outputRange: [1.1, 1] }) },
              ],
            }}
          />
          <View style={styles.shade} />
          <View style={styles.edge} />
        </Animated.View>
      ) : null}

      {fixed ? (
        <View style={[styles.fill, { marginTop: bar }]}>
          {top ? <View style={styles.top}>{top}</View> : null}
          <View style={[styles.fill, contentStyle]}>{children}</View>
        </View>
      ) : (
        <Animated.ScrollView
          style={[styles.fill, { marginTop: bar }]}
          keyboardShouldPersistTaps="handled"
          showsVerticalScrollIndicator={false}
          scrollEventThrottle={16}
          onScroll={Animated.event([{ nativeEvent: { contentOffset: { y } } }], { useNativeDriver: true })}
          stickyHeaderIndices={top ? [1] : undefined}
          contentContainerStyle={{ paddingBottom: (footer ? 0 : insets.bottom) + space.xl }}
        >
          {hero ? (
            <Animated.View style={[styles.ribbon, { opacity: enter, transform: [{ scale: enter.interpolate({ inputRange: [0, 1], outputRange: [0.7, 1] }) }] }]}>
              <Ribbon title={title} width={RIBBON} />
              {subtitle ? <View style={styles.subtitle}><Txt v="small" tone="white" center numberOfLines={1}>{subtitle}</Txt></View> : null}
            </Animated.View>
          ) : <View />}
          {top ? <View style={styles.top}>{top}</View> : null}
          <View style={[styles.content, contentStyle]}>{children}</View>
        </Animated.ScrollView>
      )}

      {/* key: Android behaelt sonst nach dem Wechsel den alten Animationswert, und der Titel bleibt unsichtbar. */}
      <View key={hero ? 'bild' : 'leiste'} style={[styles.head, { height: bar, paddingTop: insets.top }]}>
        <Animated.View style={[StyleSheet.absoluteFill, styles.headFill, { opacity: shown }]} />
        <JuicyButton onPress={back} hitSlop={8} accessibilityRole="button" accessibilityLabel="Zurück" style={styles.back}>
          <Gloss />
          <Icon name="zurueck" size={26} />
        </JuicyButton>
        <Animated.View style={[styles.titles, { opacity: shown }]} importantForAccessibility={hero ? 'no-hide-descendants' : 'auto'}>
          <Icon name={icon} size={36} />
          <View style={styles.fill}>
            <Txt v="title" tone="white" edge numberOfLines={1} adjustsFontSizeToFit>{title}</Txt>
            {subtitle && !hero ? <Txt v="small" tone="blueSoft" numberOfLines={1}>{subtitle}</Txt> : null}
          </View>
        </Animated.View>
        {right ? <View style={styles.right}>{right}</View> : null}
      </View>

      <ErrorBar message={error} onClose={() => useAppStore.setState({ error: null })} style={[styles.error, !footer && { marginBottom: insets.bottom + space.sm }]} />
      {footer ? <View style={[styles.footer, { paddingBottom: insets.bottom + space.sm }]}>{footer}</View> : null}
    </View>
  );
}

const styles = StyleSheet.create({
  page: { flex: 1, backgroundColor: '#214C8C', backgroundImage: gradient('#2E65B4', '#173768') },
  pattern: { width: '100%', height: '100%' },
  hero: { position: 'absolute', top: 0, left: 0, right: 0, overflow: 'hidden', backgroundColor: '#3F86DE' },
  shade: { position: 'absolute', top: 0, left: 0, right: 0, height: 96, backgroundImage: 'linear-gradient(180deg, rgba(9,22,54,0.72) 0%, rgba(9,22,54,0) 100%)' },
  edge: { position: 'absolute', bottom: 0, left: 0, right: 0, height: 5, backgroundColor: colors.gold, borderTopWidth: 1.5, borderBottomWidth: 1.5, borderTopColor: '#FFE49A', borderBottomColor: colors.goldDark },
  head: { position: 'absolute', top: 0, left: 0, right: 0, flexDirection: 'row', alignItems: 'center', gap: space.sm, paddingHorizontal: space.md },
  headFill: { backgroundColor: colors.navy, backgroundImage: gradient('#1D3F7C', '#12284F'), borderBottomWidth: 3, borderBottomColor: colors.gold },
  back: {
    width: 44,
    height: 44,
    borderRadius: radius.md,
    alignItems: 'center',
    justifyContent: 'center',
    backgroundColor: '#2F68BE',
    backgroundImage: gradient('#6EA8F5', '#2F68BE'),
    borderWidth: 1.5,
    borderBottomWidth: 4,
    borderColor: '#0E2450',
  },
  titles: { flex: 1, flexDirection: 'row', alignItems: 'center', gap: space.sm },
  right: { backgroundColor: 'rgba(13,29,64,0.78)', borderRadius: radius.full, borderWidth: 1.5, borderColor: 'rgba(255,255,255,0.22)', paddingHorizontal: 10, paddingVertical: 4 },
  ribbon: { marginTop: ART - 40, alignItems: 'center' },
  subtitle: { marginTop: -8, maxWidth: '92%', borderRadius: radius.full, backgroundColor: 'rgba(13,29,64,0.72)', paddingHorizontal: space.md, paddingVertical: 3 },
  top: { paddingHorizontal: space.md, paddingTop: space.sm },
  fill: { flex: 1 },
  content: { padding: space.md, gap: space.md },
  error: { margin: space.sm },
  footer: { padding: space.md, backgroundColor: colors.navy, backgroundImage: gradient('#1D3F7C', '#12284F'), borderTopWidth: 3, borderTopColor: colors.gold },
});
