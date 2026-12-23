import React from 'react';
import { StyleSheet, View } from 'react-native';
import type { ClanBanner, GameConfig } from '@village-wars/shared';
import { colors, radius, space } from '../../theme';
import { Icon } from '../ui/Icon';
import { JuicyButton } from '../ui/JuicyButton';
import { Txt } from '../ui/Txt';
import { BANNER_SYMBOLS, ClanBannerView } from './ClanBannerView';

const SHAPES: Record<string, string> = { shield: 'Schild', banner: 'Banner', rounded: 'Rund', pennant: 'Wimpel' };

/**
 * Banner-Baukasten (Phase 4, Abschnitt 10): Form, Farben und Symbol. Alle
 * Optionen kommen aus config.clan.banner_options. Kein Bild-Upload.
 */
export function BannerEditor({ config, banner, onChange }: { config: GameConfig; banner: ClanBanner; onChange: (b: ClanBanner) => void }): React.ReactElement {
  const opt = config.clan.banner_options;
  return (
    <View style={styles.wrap}>
      <View style={styles.preview}><ClanBannerView banner={banner} size={104} /></View>
      <Txt v="label" tone="soft">Form</Txt>
      <View style={styles.row}>
        {opt.shapes.map((s) => (
          <Pick key={s} on={banner.shape === s} label={SHAPES[s] ?? s} onPress={() => onChange({ ...banner, shape: s })} style={styles.shape}>
            <Txt v="label" tone={banner.shape === s ? 'white' : 'ink'}>{SHAPES[s] ?? s}</Txt>
          </Pick>
        ))}
      </View>
      <Txt v="label" tone="soft">Symbol</Txt>
      <View style={styles.row}>
        {opt.symbols.map((s) => (
          <Pick key={s} on={banner.symbol === s} label={BANNER_SYMBOLS[s]?.label ?? s} onPress={() => onChange({ ...banner, symbol: s })} style={styles.symbol}>
            <Icon name={BANNER_SYMBOLS[s]?.icon ?? 'schwert'} size={34} />
          </Pick>
        ))}
      </View>
      <Txt v="label" tone="soft">Hauptfarbe</Txt>
      <Colors colors={opt.colors} selected={banner.primary_color} onSelect={(c) => onChange({ ...banner, primary_color: c })} />
      <Txt v="label" tone="soft">Rand</Txt>
      <Colors colors={opt.colors} selected={banner.secondary_color} onSelect={(c) => onChange({ ...banner, secondary_color: c })} />
    </View>
  );
}

function Pick({ on, label, onPress, style, children }: { on: boolean; label: string; onPress: () => void; style: object; children: React.ReactNode }): React.ReactElement {
  return (
    <JuicyButton onPress={onPress} accessibilityRole="radio" accessibilityState={{ checked: on }} accessibilityLabel={label} style={[styles.pick, style, on && styles.pickOn]}>
      {children}
    </JuicyButton>
  );
}

function Colors({ colors: list, selected, onSelect }: { colors: string[]; selected: string; onSelect: (c: string) => void }): React.ReactElement {
  return (
    <View style={styles.row}>
      {list.map((c, i) => (
        <JuicyButton key={c} onPress={() => onSelect(c)} accessibilityRole="radio" accessibilityState={{ checked: selected === c }} accessibilityLabel={`Farbe ${i + 1}`}
          style={[styles.color, { backgroundColor: c }, selected === c && styles.colorOn]}>
          {selected === c ? <Icon name="haken" size={22} /> : null}
        </JuicyButton>
      ))}
    </View>
  );
}

const styles = StyleSheet.create({
  wrap: { gap: 6 },
  preview: { alignItems: 'center', paddingVertical: space.sm },
  row: { flexDirection: 'row', flexWrap: 'wrap', gap: 6 },
  pick: { alignItems: 'center', justifyContent: 'center', borderRadius: radius.md, backgroundColor: '#FFFDF6', borderWidth: 1.5, borderBottomWidth: 3, borderColor: '#BFA36C' },
  pickOn: { backgroundColor: colors.royal, borderColor: colors.gold, borderWidth: 2.5 },
  shape: { minHeight: 40, paddingHorizontal: space.md },
  symbol: { width: 50, height: 50 },
  color: { width: 42, height: 42, borderRadius: 21, borderWidth: 2, borderColor: '#BFA36C', alignItems: 'center', justifyContent: 'center' },
  colorOn: { borderColor: colors.gold, borderWidth: 4 },
});
