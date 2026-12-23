import React from 'react';
import { ScrollView, StyleSheet, View } from 'react-native';
import { colors, gradient, radius, shadows, space } from '../../theme';
import { Badge } from './Bits';
import { Gloss, Nudge } from './Gloss';
import { Icon, type IconName } from './Icon';
import { JuicyButton } from './JuicyButton';
import { SectionTitle, Sheet } from './Panel';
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
            <SectionTitle tone="ink">{g.title}</SectionTitle>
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
                  <Gloss r={13} />
                  <Nudge on={!!it.badge}><Icon name={it.icon} size={50} /></Nudge>
                  <Txt v="label" tone="white" edge center numberOfLines={1} adjustsFontSizeToFit style={styles.label}>{it.label}</Txt>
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
    alignItems: 'center', justifyContent: 'center', gap: 4, minHeight: 92, borderRadius: radius.lg, paddingHorizontal: 3,
    backgroundColor: '#4A82D6', backgroundImage: gradient('#79ABF0', '#2F68BE'), borderWidth: 1.5, borderBottomWidth: 5, borderColor: '#1B3F7C', boxShadow: shadows.float,
  },
  label: { fontSize: 13, lineHeight: 16 },
  badge: { position: 'absolute', top: -6, right: -4 },
});
