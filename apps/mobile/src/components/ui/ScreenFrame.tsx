import React from 'react';
import { ScrollView, StyleSheet, View, type RefreshControlProps, type StyleProp, type ViewStyle } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { useAppStore } from '../../store';
import { colors, gradient, radius, space } from '../../theme';
import { Icon, type IconName } from './Icon';
import { JuicyButton } from './JuicyButton';
import { ErrorBar } from './Panel';
import { Txt } from './Txt';
import { useBack } from './useBack';

interface Props {
  title: string;
  icon: IconName;
  /** Kleine Zeile unter dem Titel. */
  subtitle?: string;
  /** Rechts in der Kopfzeile, z. B. Vorrat. */
  right?: React.ReactNode;
  /** Fest unter der Kopfzeile (Reiter). */
  top?: React.ReactNode;
  /** Fest am unteren Rand. */
  footer?: React.ReactNode;
  /** Ohne eigenes Scrollen (der Inhalt scrollt selbst). */
  fixed?: boolean;
  refreshControl?: React.ReactElement<RefreshControlProps>;
  contentStyle?: StyleProp<ViewStyle>;
  /** Standard: zurueck ins Dorf. */
  onBack?: () => void;
  children: React.ReactNode;
}

/** Rahmen aller Bildschirme: gleiche Kopfzeile, gleicher Zurueck-Knopf, gleiche Abstaende. */
export function ScreenFrame({ title, icon, subtitle, right, top, footer, fixed, refreshControl, contentStyle, onBack, children }: Props): React.ReactElement {
  const insets = useSafeAreaInsets();
  const setScreen = useAppStore((s) => s.setScreen);
  const error = useAppStore((s) => s.error);
  const back = onBack ?? (() => setScreen('village'));
  useBack(back);
  return (
    <View style={styles.page}>
      <View style={[styles.head, { paddingTop: insets.top + space.sm }]}>
        <JuicyButton onPress={back} hitSlop={8} accessibilityRole="button" accessibilityLabel="Zurück" style={styles.back}>
          <Icon name="zurueck" size={26} />
        </JuicyButton>
        <Icon name={icon} size={38} />
        <View style={styles.titles}>
          <Txt v="title" tone="white" edge numberOfLines={1} adjustsFontSizeToFit>{title}</Txt>
          {subtitle ? <Txt v="small" tone="blueSoft" numberOfLines={1}>{subtitle}</Txt> : null}
        </View>
        {right}
      </View>
      {top ? <View style={styles.top}>{top}</View> : null}
      {fixed ? (
        <View style={[styles.fill, contentStyle]}>{children}</View>
      ) : (
        <ScrollView
          style={styles.fill}
          refreshControl={refreshControl}
          keyboardShouldPersistTaps="handled"
          showsVerticalScrollIndicator={false}
          contentContainerStyle={[styles.content, { paddingBottom: (footer ? 0 : insets.bottom) + space.xl }, contentStyle]}
        >
          {children}
        </ScrollView>
      )}
      <ErrorBar message={error} onClose={() => useAppStore.setState({ error: null })} style={[styles.error, !footer && { marginBottom: insets.bottom + space.sm }]} />
      {footer ? <View style={[styles.footer, { paddingBottom: insets.bottom + space.sm }]}>{footer}</View> : null}
    </View>
  );
}

const styles = StyleSheet.create({
  page: { flex: 1, backgroundColor: '#214C8C', backgroundImage: gradient('#2E65B4', '#173768') },
  head: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: space.sm,
    paddingHorizontal: space.md,
    paddingBottom: space.sm + 2,
    backgroundColor: colors.navy,
    borderBottomWidth: 3,
    borderBottomColor: colors.gold,
  },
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
  titles: { flex: 1 },
  top: { paddingHorizontal: space.md, paddingTop: space.md },
  fill: { flex: 1 },
  content: { padding: space.md, gap: space.md },
  error: { margin: space.sm },
  footer: { padding: space.md, backgroundColor: colors.navy, borderTopWidth: 2, borderTopColor: '#0E2450' },
});
