import React from 'react';
import { Image, StyleSheet, View, type StyleProp, type ViewStyle } from 'react-native';
import type { TextVariant } from '../../theme';
import { DECOR } from './headerSources';
import { Txt } from './Txt';

const BANDS = { blue: DECOR.band_blau, red: DECOR.band_rot, grey: DECOR.band_grau } as const;

/** Schriftband mit Titel (ui_schmuck.py). Der Text sitzt auf dem gewoelbten Mittelstueck. */
export function Ribbon({ title, tone = 'blue', width, v = 'title', style }: {
  title: string; tone?: keyof typeof BANDS; width: number; v?: TextVariant; style?: StyleProp<ViewStyle>;
}): React.ReactElement {
  const band = BANDS[tone];
  const height = width / band.ratio;
  return (
    <View style={[{ width, height }, style]} accessible accessibilityRole="header" accessibilityLabel={title}>
      <Image source={band.src} style={{ position: 'absolute', width, height }} resizeMode="stretch" fadeDuration={0} accessible={false} />
      <View style={[styles.text, { left: width * 0.17, right: width * 0.17, height: height * 0.78 }]}>
        <Txt v={v} tone="white" edge center numberOfLines={1} adjustsFontSizeToFit>{title}</Txt>
      </View>
    </View>
  );
}

const styles = StyleSheet.create({ text: { position: 'absolute', top: 0, justifyContent: 'center' } });
