import { useEffect } from 'react';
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
import { DailyRewardSheet } from './src/components/ui/DailyRewardSheet';
import { Icon } from './src/components/ui/Icon';
import { Loading } from './src/components/ui/Panel';
import { Txt } from './src/components/ui/Txt';
import { freeMemory } from './src/rendering/freeMemory';
import { colors, fontSources, gradient } from './src/theme';

/**
 * App-Shell (Phase 2–4): lädt zuerst die game-config (GET /api/config), zeigt
 * dann Login/Registrierung, danach den VillageScreen mit isometrischem Dorf,
 * – sobald ein Kampf/Matchmaking läuft – den BattleScreen, und über die Kopfzeile
 * den Clan- bzw. Rangliste-Screen (Phase 4).
 */
export default function App() {
  const { config, configLoading, configError, token, authBootstrapping, battlePhase, activeScreen, reduceEffects, initConfig, tryAutoLogin } =
    useAppStore();
  const [fontReady, fontError] = useFonts(fontSources);

  useEffect(() => {
    void (async () => {
      await initConfig();
      // Gespeicherten Token laden und ohne Eingabe einloggen (überspringt Anmelden-Screen).
      await tryAutoLogin();
    })();
  }, [initConfig, tryAutoLogin]);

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

  const screen = !config ? (
    <View style={styles.center}>
      {configError ? (
        <>
          <Icon name="schloss" size={72} />
          <Txt v="title" tone="white" edge center>Keine Verbindung zum Server</Txt>
          <Txt tone="blueSoft" center>{configError}</Txt>
          <Txt v="small" tone="blueSoft" center>Läuft das Backend? EXPO_PUBLIC_API_URL prüfen.</Txt>
        </>
      ) : (
        <Loading>{configLoading ? 'Dein Dorf wird geladen …' : 'Starte …'}</Loading>
      )}
    </View>
  ) : authBootstrapping ? (
    <View style={styles.center}>
      <Loading>Anmeldung wird geprüft …</Loading>
    </View>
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
      </View>
    </SafeAreaProvider>
  );
}

const styles = StyleSheet.create({
  safe: { flex: 1, backgroundColor: colors.night },
  center: { flex: 1, alignItems: 'center', justifyContent: 'center', gap: 12, padding: 24, backgroundColor: colors.navy, backgroundImage: gradient('#2E65B4', '#173768') },
});
