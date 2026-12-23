import React from 'react';
import { StyleSheet, View, type StyleProp, type ViewStyle } from 'react-native';
import { colors, gradient, radius, space, text } from '../../theme';
import { Icon, type IconName } from './Icon';
import { JuicyButton } from './JuicyButton';
import { Txt } from './Txt';
import { fmt } from './format';

/** Mengen, die als Kosten, Belohnung oder Beute gezeigt werden. */
export interface Amounts {
  wood?: number;
  stone?: number;
  gold?: number;
  gems?: number;
  gold_bars?: number;
}
export const AMOUNT_ICONS: Record<keyof Amounts, IconName> = { wood: 'holz', stone: 'stein', gold: 'gold', gems: 'juwel', gold_bars: 'barren' };
export const AMOUNT_NAMES: Record<keyof Amounts, string> = { wood: 'Holz', stone: 'Stein', gold: 'Gold', gems: 'Diamanten', gold_bars: 'Goldbarren' };
const KEYS = Object.keys(AMOUNT_ICONS) as (keyof Amounts)[];

interface AmountRowProps {
  amounts: Amounts;
  /** Vorrat: was davon nicht reicht, wird rot. */
  have?: Amounts;
  /** Vorzeichen, z. B. „+" bei Belohnungen. */
  sign?: string;
  size?: 'sm' | 'md' | 'lg';
  tone?: 'ink' | 'white';
  /** Text, wenn nichts zu zahlen ist. */
  free?: string;
  style?: StyleProp<ViewStyle>;
}

/** Rohstoff-Mengen mit Symbol, z. B. Kosten oder Belohnung. */
export function AmountRow({ amounts, have, sign = '', size = 'sm', tone = 'ink', free, style }: AmountRowProps): React.ReactElement {
  const v = size === 'lg' ? 'title' : size === 'md' ? 'heading' : 'label';
  const icon = size === 'lg' ? 30 : size === 'md' ? 24 : 18;
  const shown = KEYS.filter((k) => (amounts[k] ?? 0) > 0);
  return (
    <View
      style={[styles.amounts, style]}
      accessible
      accessibilityLabel={shown.map((k) => `${fmt(amounts[k]!)} ${AMOUNT_NAMES[k]}`).join(', ') || free}
    >
      {shown.length === 0 && free ? <Txt v={v} tone={tone === 'white' ? 'white' : 'good'} edge={tone === 'white'}>{free}</Txt> : null}
      {shown.map((k) => {
        const short = have !== undefined && (have[k] ?? 0) < amounts[k]!;
        return (
          <View key={k} style={styles.amount}>
            <Icon name={AMOUNT_ICONS[k]} size={icon} />
            <Txt v={v} tone={tone} edge={tone === 'white'} style={short && (tone === 'white' ? styles.shortOnDark : styles.short)}>
              {sign}
              {fmt(amounts[k]!)}
            </Txt>
          </View>
        );
      })}
    </View>
  );
}

/** Roter Zaehler an einem Knopf; bei 0 unsichtbar. */
export function Badge({ count, style }: { count?: number; style?: StyleProp<ViewStyle> }): React.ReactElement | null {
  if (!count) return null;
  return (
    <View style={[styles.badge, style]}>
      <Txt v="tiny" tone="white">{count > 99 ? '99+' : count}</Txt>
    </View>
  );
}

/** Fortschrittsleiste, wahlweise mit Text darauf. */
export function Bar({ value, max, color = colors.good, label, height = label ? 20 : 10, style }: {
  value: number; max: number; color?: string; label?: string; height?: number; style?: StyleProp<ViewStyle>;
}): React.ReactElement {
  const pct = Math.max(0, Math.min(100, (value / Math.max(1, max)) * 100));
  return (
    <View style={[styles.bar, { height, borderRadius: height / 2 }, style]} accessibilityRole="progressbar" accessibilityValue={{ min: 0, max: 100, now: Math.round(pct) }}>
      {pct > 0 ? <View style={[styles.fill, { width: `${pct}%`, borderRadius: height / 2, backgroundColor: color }]} /> : null}
      {label ? <Txt v="tiny" tone="white" edge center style={{ lineHeight: height - 3 }}>{label}</Txt> : null}
    </View>
  );
}

/** Kleine Beschriftung mit Symbol (Stufe, Zeit, Platzbedarf …). */
export function Chip({ icon, children, tone = 'paper', style }: {
  icon?: IconName; children: React.ReactNode; tone?: 'paper' | 'blue' | 'gold' | 'green' | 'red' | 'purple'; style?: StyleProp<ViewStyle>;
}): React.ReactElement {
  const dark = tone !== 'paper';
  return (
    <View style={[styles.chip, { backgroundColor: CHIP[tone] }, style]}>
      {icon ? <Icon name={icon} size={16} /> : null}
      <Txt v="small" tone={dark ? 'white' : 'ink'} style={styles.chipText}>{children}</Txt>
    </View>
  );
}
const CHIP = { paper: colors.cardDim, blue: colors.royal, gold: '#B87410', green: colors.good, red: colors.bad, purple: colors.purple } as const;

export interface Tab<T extends string> {
  id: T;
  title: string;
  icon?: IconName;
  badge?: number;
}

/** Reiter; der aktive hebt sich golden ab. */
export function Tabs<T extends string>({ tabs, active, onChange, style }: {
  tabs: readonly Tab<T>[]; active: T; onChange: (id: T) => void; style?: StyleProp<ViewStyle>;
}): React.ReactElement {
  return (
    <View style={[styles.tabs, style]} accessibilityRole="tablist">
      {tabs.map((t) => {
        const on = t.id === active;
        return (
          <JuicyButton
            key={t.id}
            wrapStyle={styles.tabWrap}
            onPress={() => onChange(t.id)}
            accessibilityRole="tab"
            accessibilityState={{ selected: on }}
            accessibilityLabel={t.title}
            style={[styles.tab, on && styles.tabOn]}
          >
            {t.icon ? <Icon name={t.icon} size={22} /> : null}
            <Txt v="label" tone={on ? 'ink' : 'blueSoft'} numberOfLines={1} adjustsFontSizeToFit style={styles.tabText}>{t.title}</Txt>
            <Badge count={t.badge} style={styles.tabBadge} />
          </JuicyButton>
        );
      })}
    </View>
  );
}

const styles = StyleSheet.create({
  amounts: { flexDirection: 'row', flexWrap: 'wrap', alignItems: 'center', columnGap: space.sm, rowGap: 2 },
  amount: { flexDirection: 'row', alignItems: 'center', gap: 3 },
  short: { color: colors.bad },
  shortOnDark: { color: '#FFC2B8' },
  badge: {
    minWidth: 20,
    height: 20,
    borderRadius: 10,
    paddingHorizontal: 5,
    alignItems: 'center',
    justifyContent: 'center',
    backgroundColor: colors.badge,
    borderWidth: 1.5,
    borderColor: colors.white,
  },
  bar: { backgroundColor: '#4A3A28', borderWidth: 1.5, borderColor: '#2E2114', overflow: 'hidden', justifyContent: 'center', boxShadow: '0 1px 0 rgba(255,255,255,0.55)' },
  fill: { position: 'absolute', left: 0, top: 0, bottom: 0, backgroundImage: 'linear-gradient(180deg, rgba(255,255,255,0.55) 0%, rgba(255,255,255,0.10) 46%, rgba(0,0,0,0.10) 54%, rgba(0,0,0,0.18) 100%)' },
  chip: { flexDirection: 'row', alignItems: 'center', alignSelf: 'flex-start', gap: 4, borderRadius: radius.sm, paddingHorizontal: 7, paddingVertical: 3 },
  chipText: { ...text.small, fontWeight: '800' },
  tabs: { flexDirection: 'row', gap: 6, padding: 5, borderRadius: radius.lg, backgroundColor: colors.navy, borderWidth: 1.5, borderColor: '#0B1938', boxShadow: 'inset 0 2px 3px rgba(0,0,0,0.35), 0 1px 0 rgba(255,255,255,0.22)' },
  tabWrap: { flex: 1 },
  tab: { minHeight: 40, borderRadius: radius.md, flexDirection: 'row', alignItems: 'center', justifyContent: 'center', gap: 5, paddingHorizontal: 4 },
  tabOn: { backgroundColor: colors.gold, backgroundImage: gradient('#FFE07F', '#EFA526'), boxShadow: 'inset 0 2px 0 rgba(255,255,255,0.6), 0 2px 0 rgba(0,0,0,0.35)' },
  tabText: { flexShrink: 1 },
  tabBadge: { position: 'absolute', top: -5, right: -2 },
});
