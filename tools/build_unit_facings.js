/**
 * Menschen-Einheiten-FACING-MASTER (768) → 512-App-Assets herunterskalieren.
 * Reine App-Integration (kein Blender-Aufruf): die Blender-Renders liegen als
 *   design/blender/units/archer/menschen_archer_<state>_az<AZ>.png (768, transparent)
 * und werden proportional auf die 512-Leinwand skaliert nach
 *   apps/mobile/src/assets/factions/humans/units/archer_<state>_az<AZ>.png
 *
 * Konvention wie der bestehende Archer: quadratische Leinwand, proportionaler
 * lanczos3-Downscale → der Fußpunkt-ANKER (0..1) ist skalierungsinvariant und
 * stammt direkt aus dem Blender-ANCHOR-Output (archer_export_facing.py); er wird
 * getrennt in manifest.json → unit_poses gepflegt (NICHT hier neu berechnet).
 *
 *   node tools/build_unit_facings.js
 *
 * STATES (Standbilder je Facing) und FRAME_JOBS (Einzelframes von Bildfolgen)
 * steuern, was (neu) erzeugt wird. Aktuell: die Angriffs-Frames f00/f01.
 */
const fs = require('fs');
const path = require('path');
const sharp = require(path.join(__dirname, '..', 'node_modules', 'sharp'));

const ROOT = path.join(__dirname, '..');
const SRC = path.join(ROOT, 'design', 'blender', 'units', 'archer');
const DST = path.join(ROOT, 'apps', 'mobile', 'src', 'assets', 'factions', 'humans', 'units');
const CANVAS = 512;

const UNIT = 'archer';
const AZ = [45, 135, 225, 315];
// Zu (re)generierende Standbild-Zustände (je Facing eine Datei). walk/idle laufen
// als Bildfolgen aus char1_walk_sheet.py. Das Angriffs-Standbild ist das Ziel-
// Frame der Angriffsfolge und wird zusammen mit f00/f01 aus attack_frames_render.py
// erzeugt — deshalb immer mit ihnen zusammen gebaut (sonst springt die Folge).
const STATES = ['attack'];
// Einzelframes von Bildfolgen (2026-12-19): Angriff f00 = Loesen, f01 = Nachladen.
const FRAME_JOBS = { attack: ['f00', 'f01'] };

(async () => {
  const jobs = [
    ...STATES.flatMap((state) => AZ.map((az) => ({ name: `${UNIT}_${state}_az${az}` }))),
    ...Object.entries(FRAME_JOBS).flatMap(([state, fs]) =>
      AZ.flatMap((az) => fs.map((f) => ({ name: `${UNIT}_${state}_az${az}_${f}` })))),
  ];
  for (const { name } of jobs) {
    const src = path.join(SRC, `menschen_${name}.png`);
    const dst = path.join(DST, `${name}.png`);
    if (!fs.existsSync(src)) {
      console.log(`FEHLT  ${path.basename(src)} — übersprungen`);
      continue;
    }
    await sharp(src)
      .resize(CANVAS, CANVAS, { kernel: 'lanczos3' })
      .png()
      .toFile(dst);
    console.log(`OK     ${path.basename(src)} → ${path.basename(dst)} (${CANVAS}²)`);
  }
  console.log('\nFacing-Master aktualisiert. Anker in manifest.json → unit_poses pflegen.');
})();
