import React, { useState } from 'react';
import { ScrollView, StyleSheet, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import type { FactionId } from '@village-wars/shared';
import { hasAccount } from '../api/client';
import { Tabs } from '../components/ui/Bits';
import { Field } from '../components/ui/Field';
import { GameButton } from '../components/ui/GameButton';
import { JuicyButton } from '../components/ui/JuicyButton';
import { ErrorBar } from '../components/ui/Panel';
import { Logo, TitleScene } from '../components/ui/TitleScene';
import { Txt } from '../components/ui/Txt';
import { useAppStore } from '../store';
import { colors, gradient, radius, shadows, space } from '../theme';

/** Anmelden und Konto erstellen. */
export function AuthScreen(): React.ReactElement {
  const { config, authLogin, authRegister } = useAppStore();
  const insets = useSafeAreaInsets();
  const [mode, setMode] = useState<'login' | 'register'>(hasAccount() ? 'login' : 'register');
  const [username, setUsername] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [faction, setFaction] = useState<FactionId>('humans');
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const register = mode === 'register';
  const factions = config ? (Object.keys(config.factions) as FactionId[]) : [];
  const chosen = config?.factions[faction];

  const submit = async () => {
    setError(null);
    setBusy(true);
    try {
      if (register) await authRegister({ username, email, password, faction });
      else await authLogin(username || email, password);
    } catch (e) {
      const msg =
        typeof e === 'object' && e && 'response' in e
          ? ((e as { response?: { data?: { error?: { message?: string } } } }).response?.data?.error?.message ?? 'Fehlgeschlagen')
          : e instanceof Error ? e.message : 'Fehlgeschlagen';
      setError(msg);
    } finally {
      setBusy(false);
    }
  };

  return (
    <TitleScene>
    <ScrollView
      keyboardShouldPersistTaps="handled"
      contentContainerStyle={[styles.wrap, { paddingTop: insets.top + (register ? space.md : space.xl + space.md), paddingBottom: insets.bottom + space.xl }]}
    >
      <Logo size={register ? 0.72 : 1} />
      {/* Anmelden: Das Fenster steht unten, die Insel bleibt frei. */}
      <View style={register ? styles.gap : styles.fill} />
      <View style={styles.card}>
        <Tabs tabs={[{ id: 'register', title: 'Neues Konto' }, { id: 'login', title: 'Anmelden' }]} active={mode} onChange={setMode} />
        <Field label={register ? 'Spielername' : 'Spielername oder E-Mail'} autoCapitalize="none" autoCorrect={false} value={username} onChangeText={setUsername} />
        {register ? <Field label="E-Mail" autoCapitalize="none" keyboardType="email-address" value={email} onChangeText={setEmail} /> : null}
        <Field label={register ? 'Passwort (mindestens 8 Zeichen)' : 'Passwort'} secureTextEntry value={password} onChangeText={setPassword} />
        {register ? (
          <View style={styles.block}>
            <Txt v="label" tone="soft">Dein Volk</Txt>
            <View style={styles.factions}>
              {factions.map((f) => {
                const on = f === faction;
                return (
                  <JuicyButton key={f} onPress={() => setFaction(f)} wrapStyle={styles.factionWrap} style={[styles.faction, on && styles.factionOn]}
                    accessibilityRole="radio" accessibilityState={{ checked: on }} accessibilityLabel={config?.factions[f].display_name ?? f}>
                    <Txt v="label" tone={on ? 'white' : 'ink'} center numberOfLines={1} adjustsFontSizeToFit>{config?.factions[f].display_name ?? f}</Txt>
                  </JuicyButton>
                );
              })}
            </View>
            {chosen?.bonus_description ? <Txt v="small" tone="good">Stärke: {chosen.bonus_description}</Txt> : null}
            {chosen?.malus_description ? <Txt v="small" tone="bad">Schwäche: {chosen.malus_description}</Txt> : null}
          </View>
        ) : null}
        <ErrorBar message={error} onClose={() => setError(null)} />
        <GameButton title={register ? 'Los geht’s' : 'Anmelden'} size="lg" loading={busy} onPress={() => void submit()} />
      </View>
    </ScrollView>
    </TitleScene>
  );
}

const styles = StyleSheet.create({
  wrap: { flexGrow: 1, alignItems: 'center', paddingHorizontal: space.lg },
  fill: { flexGrow: 1, minHeight: 250 },
  gap: { height: space.md },
  card: { width: '100%', maxWidth: 440, gap: space.sm, padding: space.md, borderRadius: radius.xl, backgroundColor: colors.paper, backgroundImage: gradient('#FFFAEC', '#F1DFB6'), borderWidth: 3, borderColor: colors.gold, boxShadow: shadows.float },
  block: { gap: 5 },
  factions: { flexDirection: 'row', flexWrap: 'wrap', gap: 6 },
  factionWrap: { width: '48.8%' },
  faction: { minHeight: 40, justifyContent: 'center', paddingHorizontal: 6, borderRadius: radius.md, backgroundColor: colors.card, borderWidth: 1.5, borderBottomWidth: 4, borderColor: colors.line },
  factionOn: { backgroundColor: colors.royal, borderColor: '#1B3F7C' },
});
