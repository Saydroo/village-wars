/** Dungeon-Kampf ohne Emulator ansehen: rechnet eine echte Welle und zeichnet sie mit dem App-Code (dungeonScene.ts) am Rechner.
 *  node arena_vorschau.mjs <ordner> <arena.png|webp> [armee="knight:8 archer:12 healer:3"] [welle=4|boss] [stufe=normal] [bilder_je_s=2] [breite=412] [hoehe=915]
 *  Einzelbilder a000.png .. im Handyformat (ohne die Leiste oben). Ohne eigenes Bild ("-") nimmt es das der App. */
import { build } from 'esbuild'; import { createRequire } from 'node:module'; import fs from 'node:fs'; import path from 'node:path'; import { pathToFileURL } from 'node:url';
const W = 'C:/Users/Ufuk/Claude Code/Village-Wars/', A = W + 'apps/mobile/src/'; const req = createRequire(W + 'package.json');
const [aus, bild, armee = 'knight:8 archer:12 healer:3', welle = '4', stufe = 'normal', fps = '2', BR = '412', HO = '915'] = process.argv.slice(2); fs.mkdirSync(aus, { recursive: true });
const CanvasKit = await req('canvaskit-wasm/bin/full/canvaskit.js')({ locateFile: (f) => W + 'node_modules/canvaskit-wasm/bin/full/' + f }); globalThis.CanvasKit = CanvasKit;
const SK = W + 'node_modules/@shopify/react-native-skia/lib/module/skia/';
const ersatz = 'const alles = new Proxy({}, { get: (_, k) => (typeof k === "symbol" || k === "__esModule" ? undefined : k === "default" ? {} : () => undefined) });';
const stub = { name: 'stub', setup(b) {
  b.onResolve({ filter: /^@shopify\/react-native-skia$/ }, () => ({ path: 'skia', namespace: 'v' }));
  b.onLoad({ filter: /^skia$/, namespace: 'v' }, () => ({ resolveDir: W, contents: `const { JsiSkApi } = require(${JSON.stringify(SK + 'web/JsiSkia.js')}); ${ersatz} module.exports = Object.assign(Object.create(alles), require(${JSON.stringify(SK + 'types/index.js')}), { Skia: JsiSkApi(globalThis.CanvasKit) });` }));
  b.onResolve({ filter: /\.(webp|png|jpg|ttf|otf)$/ }, (a) => ({ path: a.path, namespace: 'bild' })); b.onLoad({ filter: /.*/, namespace: 'bild' }, () => ({ contents: 'module.exports = 0;' }));
  b.onResolve({ filter: /^(react|react-native|expo|@expo|@react)([-/].*)?$|^react\/jsx/ }, (a) => (a.importer.includes('react-native-skia') ? undefined : { path: a.path, namespace: 'leer' })); b.onLoad({ filter: /.*/, namespace: 'leer' }, () => ({ contents: ersatz + 'module.exports = Object.create(alles);' }));
} };
const tmp = path.join(path.resolve(aus), '_app.mjs');
await build({ stdin: { resolveDir: A + 'rendering', loader: 'ts', contents: `export { drawArena, placeArena, frameArena } from './dungeonScene'; export { rgba } from './effects/battleFx'; export { ARENA } from '../components/battle/sceneSources'; export { Skia } from '@shopify/react-native-skia'; export * from '@village-wars/shared';` },
  bundle: true, format: 'esm', platform: 'node', outfile: tmp, plugins: [stub], logLevel: 'error', loader: { '.js': 'jsx' }, banner: { js: "import { createRequire as __cr } from 'node:module'; const require = __cr(import.meta.url);" } });
const M = await import(pathToFileURL(tmp).href); fs.unlinkSync(tmp); const { rgba, Skia, ARENA } = M;
const cfg = JSON.parse(fs.readFileSync(W + 'server/config/game-config.json', 'utf8')), laden = (f) => Skia.Image.MakeImageFromEncoded(Skia.Data.fromBytes(new Uint8Array(fs.readFileSync(f))));
const diff = cfg.dungeon.difficulties.find?.((d) => d.id === stufe) ?? cfg.dungeon.difficulties[stufe] ?? cfg.dungeon.difficulties[0], boss = welle === 'boss';
const army = Object.fromEntries(armee.split(' ').map((p) => p.split(':')).map(([t, n]) => [t, Number(n)]));
const replay = M.simulateDungeonWave(cfg, { playerArmy: army, playerFaction: 'humans', playerUnitLevels: {}, enemyGroups: boss ? M.generateDungeonBoss(cfg, diff) : M.generateDungeonWave(cfg, 7, Number(welle), diff), enemyFaction: cfg.dungeon.npc_faction,
  captureReplay: true, replayIntervalTicks: cfg.dungeon.replay_capture_interval_ticks, replayMaxFrames: cfg.dungeon.replay_max_frames }).replay;
// Sammelbilder wie build() in unitSheets.ts
const U = A + 'assets/factions/humans/units/', DATA = JSON.parse(fs.readFileSync(U + 'bewegung.json', 'utf8')), E = M.unitDisplayWidth(512 / 3.1), sheets = {}, mal = (l) => l?.map(([x, y]) => [x * E, y * E]) ?? null;
for (const t of new Set(replay.frames[0].units.map((u) => u.unit_type))) if (DATA[t]) for (const f of ['az45', 'az135', 'az225', 'az315']) {
  const { ppu, clips, richtungen, oben, schatten, stich, abstand } = DATA[t], s = E / ppu, fr = richtungen[f];
  sheets[`${t}|${f}`] = { image: laden(U + `${t}_${f}.webp`), scale: s, top: oben ? -oben * E : -fr.idle[0][5] * s, shadow: schatten ? schatten * E : 10, reach: stich ? stich * E : 24, stand: (abstand ?? 0) * E,
    clips: Object.fromEntries(Object.entries(fr).map(([n, l]) => { const c = clips[n], v = c.stein?.[f]; return [n, { fps: c.fps, loop: c.loop, hits: c.schuss ?? [], arrow: c.pfeil === true, frames: c.takte ? l.flatMap((x, i) => Array(c.takte[i]).fill(x)) : l, stone: v ? [v[0] * E, v[1] * E] : null, heal: mal(c.heil?.[f]), star: mal(c.stern?.[f]), flame: mal(c.flamme?.[f]), aid: c.segen ? { at: c.segen.t, from: mal(c.segen[f]) } : null }]; })) };
}
const w = Number(BR), h = Number(HO), Z = 2, kit = { floor: laden(bild === '-' ? A + 'assets/ui/szene/arena.webp' : bild), w: ARENA.w, h: ARENA.h, top: ARENA.floor, fires: ARENA.fires, gate: ARENA.gate, icons: {} };
const healers = new Set(Object.keys(army).filter((t) => { const d = M.findUnitDefinition(cfg, t, 'humans'); return d && M.isPureHealer({ dps: d.damage_per_second, hps: d.heal_per_second }); }));
const troops = { known: new Map(), raw: new Map(), shifts: new Map() }, mem = { walkers: {}, born: {}, bars: {}, view: null, last: 0 }, farbe = (own) => ({ icon: 0, bar: rgba(own ? '#4ADE80' : '#FF5A5A'), body: rgba(own ? '#3F7FDB' : '#C8443E'), head: rgba('#4ADE80'), outline: rgba('#160F30') });
const surface = Skia.Surface.Make(w * Z, h * Z), canvas = surface.getCanvas(), klein = Skia.Surface.Make(41, 92), kc = klein.getCanvas(), F = replay.frames, ende = F[F.length - 1].t, tempo = Math.max(Math.min(1.5, Math.max(0.8, ende / 6)), ende / 18);
let shown = -1, units = [], goal = { x: 0, y: -40, zoom: 0.8 }, n = 0; const TICK = 1000 / 30, alle = Math.round(30 / Number(fps)), dauer = (ende / tempo) * 1000 + 1500;
for (let k = 0; k * TICK < dauer; k++) {
  const now = k * TICK; let i = Math.max(0, shown); while (i < F.length - 1 && F[i + 1].t <= (now / 1000) * tempo) i++;
  if (i !== shown) { shown = i; const list = F[i].units; units = M.placeArena(troops, list, { patients: M.patientsOf(cfg, list, (u) => u.hp), healers, winner: i === F.length - 1 ? (replay.cleared ? 'player' : 'enemy') : null, boss, fires: ARENA.fires, now, look: (_, own) => farbe(own) }); if (units.length) goal = M.frameArena(units, w, h); }
  const zeigen = k % alle === 0, c = zeigen ? canvas : kc, m = zeigen ? Z : 0.1;                  // Zwischenschritte winzig zeichnen: nur die Bewegung zaehlt
  c.save(); c.scale(m, m); M.drawArena(c, kit, units, sheets, mem, goal, w, h, now + 1, false); c.restore(); surface.flush();
  if (zeigen) fs.writeFileSync(path.join(aus, `a${String(n++).padStart(3, '0')}.png`), surface.makeImageSnapshot().encodeToBytes());
}
console.log(`${n} Bilder, ${F[0].units.filter((u) => u.side === 'player').length} gegen ${F[0].units.filter((u) => u.side === 'enemy').length}, Sieg ${replay.cleared}, Zoom am Ende ${goal.zoom.toFixed(2)}`);
