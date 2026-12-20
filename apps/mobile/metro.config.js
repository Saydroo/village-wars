// Metro-Konfiguration: Seit Expo SDK 52 erkennt getDefaultConfig Monorepos
// selbst (watchFolders = Workspace-Wurzel, Aufloesung ueber die
// node_modules-Hierarchie), daher keine eigenen Einstellungen mehr noetig.
// `@village-wars/shared` wird ueber den Workspace-Symlink gefunden.
const { getDefaultConfig } = require('expo/metro-config');

module.exports = getDefaultConfig(__dirname);
