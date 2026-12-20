// Expo-Config-Plugin: Windows-spezifische Build-Einstellungen, die bei jedem
// `expo prebuild --clean` neu in den android-Ordner geschrieben werden.
//
// 1. Windows-Defender-Falle (siehe docs/STATUS.md): Gradle ohne File-Watching
//    und ohne Daemon, sonst haengen Builds an gesperrten Dateien.
//
// 2. Windows-Pfadlimit beim C++-Build: CMake legt Objektdateien unter dem
//    vollen, umgeschriebenen Quellpfad ab
//    (…/.cxx/…/CMakeFiles/reanimated.dir/C_/Users/…/Common/cpp/…). Beim
//    Android-Cross-Build gilt CMAKE_OBJECT_PATH_MAX = 1000, CMake kuerzt also
//    nie, und Ninja scheitert ab 248 Zeichen an `mkdir`. Mit 240 ersetzt CMake
//    zu lange Objektpfade per Hash, sodass jeder Pfad unter 240 Zeichen bleibt.
//    Der Wert muss groesser sein als der Objektordner selbst (~140 Zeichen),
//    sonst gibt CMake auf. Betrifft nur die Ablage der .o-Dateien, nicht den
//    erzeugten Code.
const { withGradleProperties, withProjectBuildGradle } = require('expo/config-plugins');

const MARKER = '// vw-windows-build-fixes';

const CMAKE_BLOCK = `
${MARKER}: CMake-Objektpfade kuerzen (Windows-Pfadlimit), siehe plugins/withWindowsBuildFixes.js
subprojects { sub ->
  ['com.android.library', 'com.android.application'].each { pluginId ->
    sub.plugins.withId(pluginId) {
      sub.extensions.getByName('androidComponents').finalizeDsl { ext ->
        ext.defaultConfig.externalNativeBuild.cmake.arguments('-DCMAKE_OBJECT_PATH_MAX=240')
      }
    }
  }
}
`;

const GRADLE_PROPS = [
  { key: 'org.gradle.vfs.watch', value: 'false' },
  { key: 'org.gradle.daemon', value: 'false' },
];

function withDefenderProps(config) {
  return withGradleProperties(config, (cfg) => {
    const props = cfg.modResults;
    const missing = GRADLE_PROPS.filter(
      (p) => !props.some((e) => e.type === 'property' && e.key === p.key),
    );
    if (missing.length > 0) {
      props.push({ type: 'empty' });
      props.push({
        type: 'comment',
        value: 'Windows-Defender-Falle (siehe docs/STATUS.md): kein File-Watching, kein Daemon',
      });
      for (const p of missing) props.push({ type: 'property', key: p.key, value: p.value });
    }
    return cfg;
  });
}

function withShortCmakeObjectPaths(config) {
  return withProjectBuildGradle(config, (cfg) => {
    if (cfg.modResults.language !== 'groovy') {
      throw new Error('withWindowsBuildFixes: android/build.gradle ist kein Groovy mehr, Plugin anpassen.');
    }
    const src = cfg.modResults.contents;
    if (!src.includes(MARKER)) {
      // Muss VOR den apply-plugin-Zeilen stehen: das Expo-Root-Plugin wertet
      // Module sofort aus, danach ist ihre DSL bereits final.
      const anchor = src.indexOf('apply plugin: "expo-root-project"');
      if (anchor < 0) {
        throw new Error('withWindowsBuildFixes: Anker "expo-root-project" in android/build.gradle nicht gefunden.');
      }
      cfg.modResults.contents = src.slice(0, anchor) + CMAKE_BLOCK.trimStart() + '\n' + src.slice(anchor);
    }
    return cfg;
  });
}

module.exports = function withWindowsBuildFixes(config) {
  return withShortCmakeObjectPaths(withDefenderProps(config));
};
