/** Einheiten samt Pfeil, Steinkugel, Heil-Licht, Zauberstern oder Flammensichel ohne Emulator ansehen: zeichnet mit dem echten App-Code (battleUnits.ts) am Rechner.
 *  node heil_vorschau.mjs <ordner> [sekunden=4] [einheit=healer] [ziel=knight]      Einzelbilder b000.png .. mit 30 je Sekunde
 *  Links vorn-, rechts Rueckenansicht; die Einheit steht 2 Felder vom Ziel, dessen Balken steigt (Heilung) bzw. sinkt.
 *  Wer nebenbei heilt (Erzengel), bekommt einen verletzten Ritter neben sich. */
import { build } from 'esbuild'; import { createRequire } from 'node:module'; import fs from 'node:fs'; import path from 'node:path'; import { pathToFileURL } from 'node:url';
const W = 'C:/Users/Ufuk/Claude Code/Village-Wars/', A = W + 'apps/mobile/src/'; const req = createRequire(W + 'package.json');
const [aus, sek = '4', wer = 'healer', ziel = 'knight'] = process.argv.slice(2); fs.mkdirSync(aus, { recursive: true });
const CanvasKit = await req('canvaskit-wasm/bin/full/canvaskit.js')({ locateFile: (f) => W + 'node_modules/canvaskit-wasm/bin/full/' + f }); globalThis.CanvasKit = CanvasKit;
const SK = W + 'node_modules/@shopify/react-native-skia/lib/module/skia/';
const ersatz = 'const alles = new Proxy({}, { get: (_, k) => (typeof k === "symbol" || k === "__esModule" ? undefined : k === "default" ? {} : () => undefined) });';   // was fehlt, ist eine leere Funktion
const stub = { name: 'stub', setup(b) {
  b.onResolve({ filter: /^@shopify\/react-native-skia$/ }, () => ({ path: 'skia', namespace: 'v' }));
  b.onLoad({ filter: /^skia$/, namespace: 'v' }, () => ({ resolveDir: W, contents: `const { JsiSkApi } = require(${JSON.stringify(SK + 'web/JsiSkia.js')}); ${ersatz} module.exports = Object.assign(Object.create(alles), require(${JSON.stringify(SK + 'types/index.js')}), { Skia: JsiSkApi(globalThis.CanvasKit) });` }));
  b.onResolve({ filter: /\.(webp|png|jpg|ttf|otf)$/ }, (a) => ({ path: a.path, namespace: 'bild' })); b.onLoad({ filter: /.*/, namespace: 'bild' }, () => ({ contents: 'module.exports = 0;' }));
  b.onResolve({ filter: /^(react|react-native|expo|@expo|@react)([-/].*)?$|^react\/jsx/ }, (a) => (a.importer.includes('react-native-skia') ? undefined : { path: a.path, namespace: 'leer' })); b.onLoad({ filter: /.*/, namespace: 'leer' }, () => ({ contents: ersatz + 'module.exports = Object.create(alles);' }));
} };
const tmp = path.join(path.resolve(aus), '_app.mjs');
await build({ stdin: { resolveDir: A + 'rendering', loader: 'ts', contents: `export { stepUnits, drawFigure, drawMended, drawBlow } from './battleUnits'; export { drawHpBar } from './hpBar'; export { rgba } from './effects/battleFx'; export { Skia } from '@shopify/react-native-skia'; export { unitDisplayWidth } from '@village-wars/shared';` },
  bundle: true, format: 'esm', platform: 'node', outfile: tmp, plugins: [stub], logLevel: 'error', loader: { '.js': 'jsx' }, banner: { js: "import { createRequire as __cr } from 'node:module'; const require = __cr(import.meta.url);" } });
const { stepUnits, drawFigure, drawMended, drawBlow, drawHpBar, rgba, Skia, unitDisplayWidth } = await import(pathToFileURL(tmp).href); fs.unlinkSync(tmp);
const U = A + 'assets/factions/humans/units/', DATA = JSON.parse(fs.readFileSync(U + 'bewegung.json', 'utf8')), E = unitDisplayWidth(512 / 3.1), sheets = {};
for (const t of new Set([wer, ziel, 'knight'])) for (const f of ['az45', 'az135', 'az225', 'az315']) {
  const { ppu, clips, richtungen, oben, schatten, stich, abstand } = DATA[t], s = E / ppu, fr = richtungen[f];      // wie build() in unitSheets.ts
  sheets[`${t}|${f}`] = { image: Skia.Image.MakeImageFromEncoded(Skia.Data.fromBytes(new Uint8Array(fs.readFileSync(U + `${t}_${f}.webp`)))), scale: s, top: oben ? -oben * E : -fr.idle[0][5] * s, shadow: schatten ? schatten * E : 10, reach: stich ? stich * E : 24, stand: (abstand ?? 0) * E,
    clips: Object.fromEntries(Object.entries(fr).map(([n, l]) => { const c = clips[n], v = c.stein?.[f]; return [n, { fps: c.fps, loop: c.loop, hits: c.schuss ?? [], arrow: c.pfeil === true, frames: c.takte ? l.flatMap((x, i) => Array(c.takte[i]).fill(x)) : l, stone: v ? [v[0] * E, v[1] * E] : null, heal: c.heil?.[f].map(([x, y]) => [x * E, y * E]) ?? null, star: c.stern?.[f].map(([x, y]) => [x * E, y * E]) ?? null, flame: c.flamme?.[f].map(([x, y]) => [x * E, y * E]) ?? null, aid: c.segen ? { at: c.segen.t, from: c.segen[f].map(([x, y]) => [x * E, y * E]) } : null }]; })) };
}
const B = 460, H = 230, Z = 2.4, weiss = rgba('#ffffff'), gruen = rgba('#4ADE80'), gras = rgba('#6A994E');
const paar = (n, x, y, dx, dy, f) => [[`h${n}`, wer, x, y, 'attack', f, `k${n}`], [`k${n}`, ziel, x + dx, y + dy, 'idle', f, '']].map(([id, type, px, py, anim, facing, foe]) => ({ id, type, facing, anim, x: px, y: py, depth: py, ratio: 1, phase: 0, aim: null, foe, ally: '', fell: null, bar: gruen, body: weiss, head: weiss, outline: weiss, defender: false }));
const units = [...paar(1, 150, 95, -64, 32, 'az45'), ...paar(2, 285, 160, 64, -32, 'az135')].sort((a, b) => a.depth - b.depth), mem = {}, bars = {}, heilt = !!DATA[wer].clips.attack.heil, nebenbei = !!DATA[wer].clips.attack.segen;
if (nebenbei) for (const [n, dx, dy] of [[1, 44, 26], [2, 52, 34]]) { const h = units.find((u) => u.id === `h${n}`); h.ally = `v${n}`; units.push({ ...h, id: `v${n}`, type: 'knight', x: h.x + dx, y: h.y + dy, depth: h.y + dy, anim: 'idle', foe: '', ally: '', ratio: 0.3 }); }
units.sort((a, b) => a.depth - b.depth);
const surface = Skia.Surface.Make(B * Z, H * Z), canvas = surface.getCanvas(), paint = Skia.Paint(); paint.setAntiAlias(true);
for (let i = 0; i < Number(sek) * 30; i++) {
  const t = 1000 + i * 1000 / 30, r = Math.min(1, i / (Number(sek) * 30)); for (const u of units) if (u.id[0] === 'v') u.ratio = 0.3 + 0.5 * r; else if (u.type === ziel && u.foe === '') u.ratio = heilt ? 0.25 + 0.7 * r : 1 - 0.7 * r;
  canvas.save(); canvas.scale(Z, Z); canvas.drawColor(gras); stepUnits(units, mem, sheets, t);
  for (const u of units) { const w = mem[u.id]; canvas.save(); canvas.translate(w.x, w.y); drawMended(canvas, paint, u, w, t, false); drawFigure(canvas, paint, u, w, sheets, t); drawMended(canvas, paint, u, w, t, true); if (u.ratio < 1) drawHpBar(canvas, paint, bars, u.id, u.ratio, 0, sheets[`${u.type}|${u.facing}`].top - 5, 18, 2.6, u.bar, t); canvas.restore(); }
  for (const u of units) drawBlow(canvas, paint, mem[u.id], t);
  canvas.restore(); surface.flush(); fs.writeFileSync(path.join(aus, `b${String(i).padStart(3, '0')}.png`), surface.makeImageSnapshot().encodeToBytes());
}
console.log(`${Math.ceil(Number(sek) * 30)} Bilder in ${aus}`);
