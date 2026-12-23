import React from 'react';
import { StyleSheet, View } from 'react-native';
import type { ClanBanner } from '@village-wars/shared';
import { Icon, type IconName } from '../ui/Icon';

/** Symbol des Banner-Baukastens (clan.banner_options.symbols) → eigenes Bild. */
export const BANNER_SYMBOLS: Record<string, { icon: IconName; label: string }> = {
  sword: { icon: 'schwert', label: 'Schwert' },
  axe: { icon: 'axt', label: 'Axt' },
  skull: { icon: 'totenkopf', label: 'Totenkopf' },
  tree: { icon: 'baum', label: 'Baum' },
  anchor: { icon: 'anker', label: 'Anker' },
  hammer: { icon: 'bauen', label: 'Hammer' },
  crown: { icon: 'krone', label: 'Krone' },
  wolf: { icon: 'wolf', label: 'Wolf' },
  dragon: { icon: 'drache', label: 'Drache' },
  star: { icon: 'stern', label: 'Stern' },
};

/** Rundung der Ecken je Form: Schild und Wimpel laufen unten zusammen. */
function shape(kind: string, size: number) {
  const top = kind === 'rounded' ? size / 2 : size * 0.12;
  const bottom = kind === 'rounded' ? size / 2 : kind === 'shield' ? size * 0.46 : kind === 'pennant' ? size * 0.3 : size * 0.12;
  return {
    borderTopLeftRadius: top,
    borderTopRightRadius: top,
    borderBottomLeftRadius: kind === 'pennant' ? size * 0.06 : bottom,
    borderBottomRightRadius: bottom,
  };
}

/** Clan-Banner (Form, Farben, Symbol) als kompaktes Bild. */
export function ClanBannerView({ banner, size = 40 }: { banner: ClanBanner; size?: number }): React.ReactElement {
  return (
    <View style={[styles.box, shape(banner.shape, size), { width: size, height: size, borderWidth: Math.max(2, size * 0.07), backgroundColor: banner.primary_color, borderColor: banner.secondary_color }]}>
      <Icon name={BANNER_SYMBOLS[banner.symbol]?.icon ?? 'schwert'} size={size * 0.62} />
    </View>
  );
}

const styles = StyleSheet.create({
  box: { alignItems: 'center', justifyContent: 'center' },
});
