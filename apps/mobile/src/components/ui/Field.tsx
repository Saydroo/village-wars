import React from 'react';
import { StyleSheet, TextInput, View, type StyleProp, type TextInputProps, type ViewStyle } from 'react-native';
import { colors, radius, space } from '../../theme';
import { Txt } from './Txt';

interface Props extends TextInputProps {
  label?: string;
  wrapStyle?: StyleProp<ViewStyle>;
}

/** Eingabefeld mit Beschriftung darüber. */
export function Field({ label, wrapStyle, style, ...rest }: Props): React.ReactElement {
  return (
    <View style={[styles.wrap, wrapStyle]}>
      {label ? <Txt v="label" tone="soft">{label}</Txt> : null}
      <TextInput placeholderTextColor="#A58D6C" accessibilityLabel={label ?? rest.placeholder} style={[styles.input, style]} {...rest} />
    </View>
  );
}

const styles = StyleSheet.create({
  wrap: { gap: 4 },
  input: {
    minHeight: 46, borderRadius: radius.md, borderWidth: 1.5, borderColor: '#BFA36C', backgroundColor: '#FFFDF6',
    paddingHorizontal: space.md, paddingVertical: space.sm, color: colors.ink, fontSize: 15, fontWeight: '600',
  },
});
