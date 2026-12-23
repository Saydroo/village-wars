import React from 'react';
import { ActivityIndicator, StyleSheet, View, type StyleProp, type ViewStyle } from 'react-native';
import type { SoundCue } from '../../rendering/effects';
import { buttonTones, colors, gradient, radius, space, type ButtonTone } from '../../theme';
import { Icon, type IconName } from './Icon';
import { JuicyButton } from './JuicyButton';
import { Txt } from './Txt';

const SIZES = {
  sm: { minHeight: 36, paddingHorizontal: space.md, icon: 20, v: 'label' },
  md: { minHeight: 46, paddingHorizontal: space.lg, icon: 24, v: 'heading' },
  lg: { minHeight: 56, paddingHorizontal: space.xl, icon: 32, v: 'title' },
} as const;

interface Props {
  title?: string;
  tone?: ButtonTone;
  size?: keyof typeof SIZES;
  icon?: IconName;
  /** Zusatz neben oder unter dem Titel, z. B. Kosten. */
  children?: React.ReactNode;
  /** Vorlese-Text, wenn der Titel allein nicht reicht. */
  label?: string;
  disabled?: boolean;
  loading?: boolean;
  cue?: SoundCue;
  style?: StyleProp<ViewStyle>;
  onPress?: () => void;
}

/** DER Knopf der App: Farbverlauf, helle Oberkante, dicke Unterkante, staucht beim Druecken. */
export function GameButton({ title, tone = 'green', size = 'md', icon, children, label, disabled, loading, cue, style, onPress }: Props): React.ReactElement {
  const [top, bottom, edge] = buttonTones[tone];
  const s = SIZES[size];
  const off = disabled || loading;
  const dark = tone === 'paper';
  return (
    <JuicyButton
      cue={cue}
      disabled={off}
      onPress={onPress}
      accessibilityRole="button"
      accessibilityLabel={label ?? title}
      accessibilityState={{ disabled: !!off, busy: !!loading }}
      style={[
        styles.btn,
        { minHeight: s.minHeight, paddingHorizontal: title || children ? s.paddingHorizontal : space.sm, backgroundColor: bottom, backgroundImage: gradient(top, bottom), borderColor: edge },
        off && styles.off,
      ]}
      wrapStyle={style}
    >
      <View style={styles.gloss} />
      {loading ? (
        <ActivityIndicator color={dark ? colors.ink : colors.white} />
      ) : (
        <>
          {icon ? <Icon name={icon} size={s.icon} /> : null}
          {title ? (
            <Txt v={s.v} tone={dark ? 'ink' : 'white'} edge={!dark} center numberOfLines={2} style={styles.title}>
              {title}
            </Txt>
          ) : null}
          {children ? <View style={styles.extra}>{children}</View> : null}
        </>
      )}
    </JuicyButton>
  );
}

const styles = StyleSheet.create({
  btn: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    gap: space.sm,
    paddingVertical: 5,
    borderRadius: radius.md,
    borderCurve: 'continuous',
    borderWidth: 1.5,
    borderBottomWidth: 5,
    boxShadow: '0 2px 3px rgba(20,14,4,0.28)',
  },
  /** Heller Glanz auf der oberen Haelfte. */
  gloss: { position: 'absolute', top: 2, left: 3, right: 3, height: '44%', borderRadius: 8, backgroundColor: 'rgba(255,255,255,0.24)' },
  title: { flexShrink: 1 },
  extra: { flexDirection: 'row', alignItems: 'center', gap: space.sm },
  off: { opacity: 0.45 },
});
