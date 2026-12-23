import React from 'react';
import { Text, type TextProps } from 'react-native';
import { colors, text, textEdge, type TextVariant } from '../../theme';

const TONES = {
  ink: colors.ink,
  soft: colors.inkSoft,
  white: colors.white,
  blueSoft: colors.onBlueSoft,
  gold: colors.gold,
  good: colors.good,
  bad: colors.bad,
  warn: colors.warn,
} as const;

interface Props extends TextProps {
  v?: TextVariant;
  tone?: keyof typeof TONES;
  /** Dunkler Rand, damit helle Schrift ueberall lesbar bleibt. */
  edge?: boolean;
  center?: boolean;
}

/** Alle Texte der App: Groesse und Farbe kommen aus dem Theme. */
export function Txt({ v = 'body', tone = 'ink', edge, center, style, ...rest }: Props): React.ReactElement {
  return <Text style={[text[v], { color: TONES[tone] }, edge && textEdge, center && { textAlign: 'center' }, style]} {...rest} />;
}
