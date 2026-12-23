import React from 'react';
import { ScrollView, StyleSheet, View } from 'react-native';
import { colors, radius, space } from '../../theme';
import { Badge } from './Bits';
import { Icon, type IconName } from './Icon';
import { JuicyButton } from './JuicyButton';
import { Sheet } from './Panel';
import { Txt } from './Txt';

export interface MenuItem {
  icon: IconName;
  label: string;
  onPress: () => void;
  /** Wie viel hier abholbar ist (0 = kein Zähler). */
  badge?: number;
}

export interface MenuGroup {
  title: string;
  items: MenuItem[];
}

/** Menü, nach Themen geordnet: große Symbole, vier je Zeile. */
export function MenuSheet({ groups, onClose }: { groups: MenuGroup[]; onClose: () => void }): React.ReactElement {
  return (
    <Sheet title="Menü" icon="menue" onClose={onClose}>
      <ScrollView contentContainerStyle={styles.body} showsVerticalScrollIndicator={false}>
        {groups.filter((g) => g.items.length > 0).map((g) => (
          <View key={g.title} style={styles.group}>
            <Txt v="label" tone="soft">{g.title}</Txt>
            <View style={styles.grid}>
              {g.items.map((it) => (
                <JuicyButton
                  key={it.label}
                  wrapStyle={styles.tileWrap}
                  style={styles.tile}
                  accessibilityRole="button"
                  accessibilityLabel={it.badge ? `${it.label}, ${it.badge} abholbar` : it.label}
                  onPress={() => {
                    it.onPress();
                    onClose();
                  }}
                >
                  <Icon name={it.icon} size={46} />
                  <Txt v="small" center numberOfLines={1} adjustsFontSizeToFit style={styles.label}>{it.label}</Txt>
                  <Badge count={it.badge} style={styles.badge} />
                </JuicyButton>
              ))}
            </View>
          </View>
        ))}
      </ScrollView>
    </Sheet>
  );
}

const styles = StyleSheet.create({
  body: { padding: space.md, gap: space.md },
  group: { gap: 6 },
  grid: { flexDirection: 'row', flexWrap: 'wrap', gap: space.sm },
  tileWrap: { width: '23.4%' },
  tile: {
    alignItems: 'center', justifyContent: 'center', gap: 4, minHeight: 86, borderRadius: radius.lg, paddingHorizontal: 3,
    backgroundColor: colors.card, borderWidth: 1.5, borderBottomWidth: 4, borderColor: colors.line,
  },
  label: { fontWeight: '800' },
  badge: { position: 'absolute', top: -6, right: -4 },
});
