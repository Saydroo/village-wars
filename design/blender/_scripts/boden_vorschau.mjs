// PC-Vorschau des Bodens mit derselben Zeichenbibliothek wie in der App (CanvasKit) und dem echten Shader-Quelltext.
//   node boden_vorschau.mjs <aus.png> [dorf|kampf] [x y zoom breite hoehe] [zeit] [stufe] [jahreszeiten] [tint]
// jahreszeiten: spring,summer,autumn,winter (mit Komma, dann muss %s im Dateinamen stehen).
// x, y = Weltpunkt der Bildmitte. stufe > 0 stellt ein Musterdorf dieser Stufe auf (0 = leer).
import { readFileSync, writeFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { dirname, join } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const root = join(dirname(fileURLToPath(import.meta.url)), '../../..');
const require = createRequire(join(root, 'package.json'));
const R = join(root, 'apps/mobile/src/rendering');
const { groundSource, groundColors, GROUND_PALETTES } = await import(pathToFileURL(join(R, 'groundShader.ts')));
const G = await import(pathToFileURL(join(R, 'groundLayout.ts')));
const [out, art = 'dorf', X = '0', Y = '704', Z = '0.55', W = '2000', H = '1100', t = '3', stufe = '5', zeiten = 'summer', tint] = process.argv.slice(2);
const CK = await require('canvaskit-wasm/bin/canvaskit.js')({ locateFile: (f) => join(root, 'node_modules/canvaskit-wasm/bin', f) });
const HUM = join(root, 'apps/mobile/src/assets/factions/humans');
const { readdirSync } = await import('node:fs');
const MEADOW = join(root, 'apps/mobile/src/assets/terrain/meadow');
const bild = (p) => CK.MakeImageFromEncoded(readFileSync(p));
const neuestes = (n) => bild(join(MEADOW, readdirSync(MEADOW).filter((f) => f.startsWith(n)).sort().at(-1)));
const [w, h, z] = [W, H, Z].map(Number);
for (const jahr of zeiten.split(',')) {
const ziel = out.replace('%s', jahr);
const sf = CK.MakeSurface(w, h); const c = sf.getCanvas(); const p = new CK.Paint(); p.setAntiAlias(true);
c.translate(w / 2, h / 2); c.scale(z, z); c.translate(-Number(X), -Number(Y));
const src = groundSource(G.GROUND_MAP, G.GROUND_TILE);
const fx = CK.RuntimeEffect.Make(src, (e) => { console.error('SHADER-FEHLER', e); process.exit(1); });
const pal = groundColors(GROUND_PALETTES[jahr][art === 'kampf' ? 'battle' : 'grass'], tint);
const uni = []; for (let i = 0; i < fx.getUniformCount(); i++) { const n = fx.getUniformName(i); uni.push(...(n === 'u_t' ? [Number(t)] : pal[n])); }
const lin = [CK.FilterMode.Linear, CK.MipmapMode.None];
p.setShader(fx.makeShaderWithChildren(uni, [neuestes('karte').makeShaderOptions(CK.TileMode.Clamp, CK.TileMode.Clamp, ...lin), neuestes('karte').makeShaderOptions(CK.TileMode.Repeat, CK.TileMode.Repeat, ...lin),
  neuestes('gras').makeCopyWithDefaultMipmaps().makeShaderOptions(CK.TileMode.Repeat, CK.TileMode.Repeat, CK.FilterMode.Linear, CK.MipmapMode.Linear)]));
c.drawPaint(p); p.setShader(null);
const atlas = neuestes(`atlas_${jahr}`).makeCopyWithDefaultMipmaps(); const src4 = []; const xf = [];
const { items, sprites } = G.GROUND_LAYOUTS[jahr];
for (let i = 0; i < items.length; i += 4) {
  const [k, x, y, s] = items.slice(i, i + 4); const [sx, sy, sw, sh] = sprites[k];
  src4.push(sx, sy, sx + sw, sy + sh); xf.push(s, 0, x, y);
}
c.drawAtlas(atlas, src4, xf, p, null, null, { filter: CK.FilterMode.Linear, mipmap: CK.MipmapMode.Linear });
if (Number(stufe) > 0) {
  const man = JSON.parse(readFileSync(join(HUM, 'manifest.json'), 'utf8')).building_levels;
  const dorf = [['town_hall', 22, 22], ['storage_gold', 22, 27.5], ['storage_wood', 17, 24], ['storage_stone', 27, 19.5], ['watchtower', 17, 18], ['cannon', 27, 26], ['barracks', 33, 24], ['research_lab', 22, 33], ['hero_hall', 14, 31],
    ['clan_castle', 33, 33], ['gold_mine', 9, 22], ['quarry', 25, 9], ['lumber_camp', 10, 12], ['trade_post', 36, 14], ['gold_mine', 40, 40], ['lumber_camp', 4, 38], ['quarry', 40, 5], ['watchtower', 2.5, 2.5]].sort((a, b) => a[1] + a[2] - b[1] - b[2]);
  for (const [typ, gx, gy] of dorf) {
    const e = man[typ][stufe]; const x = (gx - gy) * 32; const y = (gx + gy) * 16;
    const ls = (e.effects?.layers ?? []).filter((l) => !l.kind); const b = bild(join(HUM, 'buildings', e.file)); const dw = e.display_width; const dh = dw * b.height() / b.width();
    const L = x - e.anchor[0] * dw; const T = y - e.anchor[1] * dh;
    const mal = (im, r) => c.drawImageRectOptions(im, [0, 0, im.width(), im.height()], r, CK.FilterMode.Linear, CK.MipmapMode.None, p);
    const lage = (l) => mal(bild(join(HUM, 'buildings', l.file)), [L + l.box[0] * dw, T + l.box[1] * dh, L + l.box[2] * dw, T + l.box[3] * dh]);
    ls.filter((l) => l.z === 'back').forEach(lage); mal(b, [L, T, L + dw, T + dh]); ls.filter((l) => l.z !== 'back').forEach(lage);
  }
}
sf.flush(); writeFileSync(ziel, sf.makeImageSnapshot().encodeToBytes()); console.log('ok', ziel);
sf.delete();
}
