import React from 'react';
import { StyleSheet, Switch, View } from 'react-native';
import { useAppStore } from '../../store';
import { colors, space } from '../../theme';
import { Icon, type IconName } from './Icon';
import { Card, Sheet } from './Panel';
import { Txt } from './Txt';

/** Einstellungen: Effekte und Töne, getrennt schaltbar. */
export function SettingsSheet({ onClose }: { onClose: () => void }): React.ReactElement {
  const { reduceEffects, soundEnabled, setReduceEffects, setSoundEnabled } = useAppStore();
  return (
    <Sheet title="Einstellungen" icon="einstellungen" onClose={onClose}>
      <View style={styles.body}>
        <Row icon="stern" label="Effekte reduzieren" hint="Weniger Bewegung auf der Karte. Schont den Akku." value={reduceEffects} onChange={setReduceEffects} />
        <Row icon="horn" label="Töne" hint="Kurze Klänge bei Treffern, Ausbau und Sieg." value={soundEnabled} onChange={setSoundEnabled} />
      </View>
    </Sheet>
  );
}

function Row({ icon, label, hint, value, onChange }: { icon: IconName; label: string; hint: string; value: boolean; onChange: (v: boolean) => void }): React.ReactElement {
  return (
    <Card style={styles.row}>
      <Icon name={icon} size={34} />
      <View style={styles.text}>
        <Txt v="heading">{label}</Txt>
        <Txt v="small" tone="soft">{hint}</Txt>
      </View>
      <Switch value={value} onValueChange={onChange} accessibilityLabel={label} trackColor={{ true: colors.good, false: '#BFA98A' }} thumbColor={colors.white} />
    </Card>
  );
}

const styles = StyleSheet.create({
  body: { padding: space.md, gap: space.md },
  row: { flexDirection: 'row', alignItems: 'center', gap: space.md },
  text: { flex: 1 },
});
