import { useCallback, useEffect, useRef, useState } from 'react';
import { StyleSheet, View } from 'react-native';
import { useFonts } from 'expo-font';
import { StatusBar } from 'expo-status-bar';
import { SafeAreaProvider } from 'react-native-safe-area-context';
import { useAppStore } from './src/store';
import { AuthScreen } from './src/screens/AuthScreen';
import { VillageScreen } from './src/screens/VillageScreen';
import { BattleScreen } from './src/screens/BattleScreen';
import { ClanScreen } from './src/screens/ClanScreen';
import { LeaderboardScreen } from './src/screens/LeaderboardScreen';
import { DungeonScreen } from './src/screens/DungeonScreen';
import { ShopScreen } from './src/screens/ShopScreen';
import { AchievementsScreen } from './src/screens/AchievementsScreen';
import { ResearchScreen } from './src/screens/ResearchScreen';
import { QuestScreen } from './src/screens/QuestScreen';
import { HeroScreen } from './src/screens/HeroScreen';
import { SeasonPassScreen } from './src/screens/SeasonPassScreen';
import { OnboardingScreen } from './src/screens/OnboardingScreen';
import { EventScreen } from './src/screens/EventScreen';
import { ScreenFade } from './src/components/ui/ScreenFade';
import { ConfirmDialog } from './src/components/ui/ConfirmDialog';
import { DailyRewardSheet } from './src/components/ui/DailyRewardSheet';
import { GameButton } from './src/components/ui/GameButton';
import { Icon } from './src/components/ui/Icon';
import { Card, Loading } from './src/components/ui/Panel';
import { Logo, TitleScene } from './src/components/ui/TitleScene';
import { Txt } from './src/components/ui/Txt';
import { freeMemory } from './src/rendering/freeMemory';
import { colors, fontSources } from './src/theme';

/** So lange wartet die App ohne Verbindung bis zum nächsten eigenen Versuch. */
const RETRY_MS = 5_000;

/**
 * App-Shell (Phase 2–4): lädt zuerst die game-config (GET /api/config), zeigt
 * dann Login/Registrierung, danach den VillageScreen mit isometrischem Dorf,
 * – sobald ein Kampf/Matchmaking läuft – den BattleScreen, und über die Kopfzeile
 * den Clan- bzw. Rangliste-Screen (Phase 4).
 */
export default function App() {
  const { config, configLoading, configError, loginError, token, authBootstrapping, battlePhase, activeScreen, reduceEffects, initConfig, tryAutoLogin } =
    useAppStore();
  const [fontReady, fontError] = useFonts(fontSources);

  const busy = useRef(false);
  const [starting, setStarting] = useState(true);
  const start = useCallback(async () => {
    if (busy.current) return;
    busy.current = true;
    setStarting(true);
    if (!useAppStore.getState().config) await initConfig();
    // Gespeicherten Token laden und ohne Eingabe einloggen (überspringt Anmelden-Screen).
    if (useAppStore.getState().config) await tryAutoLogin();
    busy.current = false;
    setStarting(false);
  }, [initConfig, tryAutoLogin]);
  useEffect(() => void start(), [start]);

  // Ohne Verbindung versucht es die App von selbst weiter, bis der Server antwortet.
  const offline = !config ? configError : authBootstrapping ? loginError : null;
  useEffect(() => {
    if (!offline || starting) return;
    const id = setTimeout(() => void start(), RETRY_MS);
    return () => clearTimeout(id);
  }, [offline, starting, start]);

  // Welcher Screen ist aktiv? (steuert den Fade-Übergang)
  const screenKey = !config || authBootstrapping
    ? 'loading'
    : !token
      ? 'auth'
      : battlePhase !== 'idle'
        ? 'battle'
        : activeScreen;

  // Nach jedem Wechsel den alten Bildschirm freigeben — erst, wenn der neue steht und der Übergang vorbei ist.
  useEffect(() => {
    const id = setTimeout(freeMemory, 2_000);
    return () => clearTimeout(id);
  }, [screenKey]);

  const screen = offline ? (
    <Start>
      <Card style={styles.offline}>
        <Icon name="schloss" size={64} />
        <Txt v="title" center>Dein Dorf ist gerade nicht erreichbar</Txt>
        <Txt tone="soft" center>{offline}</Txt>
        <Txt v="small" tone="soft" center>{loginError ? 'Du bleibst angemeldet. ' : ''}Die App versucht es von selbst weiter.</Txt>
        {__DEV__ ? <Txt v="tiny" tone="soft" center>Läuft das Backend? EXPO_PUBLIC_API_URL prüfen.</Txt> : null}
        <GameButton title="Erneut versuchen" loading={starting} onPress={() => void start()} />
      </Card>
    </Start>
  ) : !config ? (
    <Start>
      <Loading>{configLoading ? 'Dein Dorf wird geladen …' : 'Starte …'}</Loading>
    </Start>
  ) : authBootstrapping ? (
    <Start>
      <Loading>Anmeldung wird geprüft …</Loading>
    </Start>
  ) : !token ? (
    <AuthScreen />
  ) : battlePhase !== 'idle' ? (
    <BattleScreen />
  ) : activeScreen === 'clan' ? (
    <ClanScreen />
  ) : activeScreen === 'leaderboard' ? (
    <LeaderboardScreen />
  ) : activeScreen === 'dungeon' ? (
    <DungeonScreen />
  ) : activeScreen === 'shop' ? (
    <ShopScreen />
  ) : activeScreen === 'achievements' ? (
    <AchievementsScreen />
  ) : activeScreen === 'research' ? (
    <ResearchScreen />
  ) : activeScreen === 'quests' ? (
    <QuestScreen />
  ) : activeScreen === 'hero' ? (
    <HeroScreen />
  ) : activeScreen === 'season_pass' ? (
    <SeasonPassScreen />
  ) : activeScreen === 'onboarding' ? (
    <OnboardingScreen />
  ) : activeScreen === 'event' ? (
    <EventScreen />
  ) : (
    <VillageScreen />
  );

  // Erst zeichnen, wenn die Schrift da ist, sonst springen alle Texte; ohne sie geht es mit der Systemschrift weiter.
  if (!fontReady && !fontError) return <View style={styles.safe} />;

  return (
    <SafeAreaProvider>
      {/* Randlos: jeder Bildschirm haelt selbst Abstand zu Uhr und Navigationsleiste. */}
      <View style={styles.safe}>
        <StatusBar style="light" />
        <ScreenFade
          screenKey={screenKey}
          durationMs={config?.effects?.screen_transition_ms ?? 240}
          reduceEffects={reduceEffects}
        >
          {screen}
        </ScreenFade>
        {token ? <DailyRewardSheet /> : null}
        <ConfirmDialog />
      </View>
    </SafeAreaProvider>
  );
}

/** Startbild mit Schriftzug; der Hinweis steht im unteren Drittel auf dem Meer. */
function Start({ children }: { children: React.ReactNode }) {
  return (
    <TitleScene>
      <View style={styles.logo}><Logo still /></View>
      <View style={styles.start}>{children}</View>
    </TitleScene>
  );
}

const styles = StyleSheet.create({
  safe: { flex: 1, backgroundColor: colors.night },
  logo: { position: 'absolute', top: '6.5%', alignSelf: 'center' },
  start: { position: 'absolute', top: '56%', left: 24, right: 24 },
  offline: { alignItems: 'center', gap: 10 },
});
