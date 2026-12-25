/** Prueft mit dem echten App-Code (client.ts, store) gegen einen kleinen Testserver: Wann bleibt man angemeldet, wann nicht?
 *  node tools/testskripte/anmeldung_pruefen.mjs   (laeuft in alle_tests.sh mit) */
import { build } from 'esbuild'; import fs from 'node:fs'; import http from 'node:http'; import os from 'node:os'; import path from 'node:path'; import assert from 'node:assert/strict'; import { pathToFileURL } from 'node:url';
const W = path.resolve(import.meta.dirname, '../..').replaceAll('\\', '/') + '/', A = W + 'apps/mobile/src/';
// Speicher des Handys und Server
const fach = (globalThis.__fach = new Map()); let lage = 'gut', gueltig = 'a1', nr = 1, abrufe = 0, freigeben = null;
const antwort = (res, code, body) => { res.writeHead(code, { 'content-type': 'application/json' }); res.end(JSON.stringify(body)); };
const server = http.createServer((req, res) => {
  let text = ''; req.on('data', (d) => (text += d)); req.on('end', () => {
    abrufe++;
    if (lage === 'weg') return req.socket.destroy();
    if (lage === 'voll') return antwort(res, 429, { error: { message: 'Zu viele Anfragen, bitte später erneut' } });
    if (lage === 'kaputt') return antwort(res, 503, {});
    if (req.url === '/api/auth/refresh') {
      if (lage === 'erneuern-weg') return req.socket.destroy();
      if (lage === 'erneuern-voll') return antwort(res, 429, {});
      if (lage === 'langsam') return void (freigeben = () => antwort(res, 200, { tokens: { accessToken: gueltig, refreshToken: 'spaet' } }));
      if (lage === 'abgelaufen' || !/^r\d+$/.test(JSON.parse(text).refreshToken)) return antwort(res, 401, { error: { message: 'Refresh abgelaufen' } });
      nr++; gueltig = `a${nr}`; return antwort(res, 200, { tokens: { accessToken: gueltig, refreshToken: `r${nr}` } });
    }
    if (req.url === '/api/config') return antwort(res, 200, JSON.parse(fs.readFileSync(W + 'server/config/game-config.json', 'utf8')));
    if (lage === 'geloescht') return antwort(res, 404, { error: { message: 'Spieler nicht gefunden' } });
    if (req.headers.authorization !== `Bearer ${gueltig}`) return antwort(res, 401, { error: { message: 'Token abgelaufen' } });
    antwort(res, 200, { player: { id: 'p1', username: 'test' }, capacities: null });
  });
});
await new Promise((ok) => server.listen(0, '127.0.0.1', ok)); process.env.EXPO_PUBLIC_API_URL = `http://127.0.0.1:${server.address().port}`;
// App-Code ohne Handy: alles aus React Native ist leer, nur der Speicher ist echt nachgebaut
const leer = 'const f = () => p; const p = new Proxy(f, { get: (_, k) => (k === "__esModule" ? undefined : k === Symbol.toPrimitive ? () => 0 : k === "then" || typeof k === "symbol" ? undefined : p), construct: () => p }); module.exports = p;';
const stub = { name: 'stub', setup(b) {
  b.onResolve({ filter: /^expo-secure-store$/ }, () => ({ path: 's', namespace: 'fach' }));
  b.onLoad({ filter: /.*/, namespace: 'fach' }, () => ({ contents: 'const m = globalThis.__fach, w = async () => { globalThis.__offen++; await new Promise((r) => setTimeout(r, 2)); globalThis.__offen--; }; export const setItemAsync = async (k, v) => { await w(); m.set(k, v); }; export const getItemAsync = async (k) => m.get(k) ?? null; export const deleteItemAsync = async (k) => { await w(); m.delete(k); };' }));
  b.onResolve({ filter: /\.(webp|png|jpg|ttf|otf|wav|mp3|ogg)$|^(react|react-native|expo|@expo|@react|@shopify)([-/].*)?$|^react\/jsx/ }, (a) => ({ path: a.path, namespace: 'leer' }));
  b.onResolve({ filter: /^socket\.io-client$/ }, () => ({ path: 'io', namespace: 'io' }));
  b.onLoad({ filter: /.*/, namespace: 'io' }, () => ({ contents: 'const s = { connected: true }; for (const k of ["on", "off", "emit", "connect", "disconnect", "removeAllListeners"]) s[k] = () => s; export const io = () => s;' }));
  b.onResolve({ filter: /rendering\/(effects|terrain)$/ }, () => ({ path: 'bild', namespace: 'bild' }));
  b.onLoad({ filter: /.*/, namespace: 'bild' }, () => ({ contents: 'export const preloadGround = () => {}, setSoundEnabled = () => {};' }));
  b.onLoad({ filter: /.*/, namespace: 'leer' }, () => ({ contents: leer }));
} };
const ordner = fs.mkdtempSync(path.join(os.tmpdir(), 'vw-anmeldung-')), datei = path.join(ordner, 'app.mjs');
// zustand braucht nur seinen Kern, die React-Anbindung ist hier ein einfacher Aufruf
await build({ stdin: { resolveDir: A, loader: 'ts', contents: "export * as client from './api/client'; export { useAppStore } from './store';" }, bundle: true, format: 'esm', platform: 'node', outfile: datei, logLevel: 'error', define: { __DEV__: 'false' },
  plugins: [{ name: 'zustand', setup(b) { b.onResolve({ filter: /^zustand$/ }, () => ({ path: 'z', namespace: 'z' })); b.onLoad({ filter: /.*/, namespace: 'z' }, () => ({ resolveDir: W, contents: "import { createStore } from 'zustand/vanilla'; export const create = (f) => { const s = createStore(f); return Object.assign(() => s.getState(), s); };" })); } }, stub],
  banner: { js: "import { createRequire as __cr } from 'node:module'; const require = __cr(import.meta.url);" } });
const { client, useAppStore } = await import(pathToFileURL(datei).href); fs.rmSync(ordner, { recursive: true });
globalThis.__offen = 0; let raus = 0;
const bis = async (f) => { for (let i = 0; i < 500; i++) { if (f()) return; await new Promise((r) => setTimeout(r, 5)); } throw new Error('wartet vergeblich'); };
// warten, bis die App nichts mehr speichert (zwischen zwei Schreibvorgaengen ist kurz keiner offen, darum mehrmals hintereinander)
const ruhe = async () => { let still = 0; await bis(() => (still = globalThis.__offen ? 0 : still + 1) >= 4); }, paar = () => [fach.get('vw_access_token'), fach.get('vw_refresh_token')];
const neu = async (l, access = 'alt') => { lage = l; raus = 0; client.setOnAuthFailure(() => raus++); client.setTokens(access, 'r1'); await ruhe(); };
const test = async (name, f) => { try { await f(); console.log('✔', name); } catch (e) { process.exitCode = 1; console.log('✖', name, '\n ', String(e.message).split('\n').slice(0, 6).join(' ')); } };

await test('neues Geraet: zuerst "Neues Konto"', async () => { await client.loadStoredTokens(); assert.equal(client.hasAccount(), false); });
await test('abgelaufene Anmeldung wird erneuert und gespeichert', async () => { await neu('gut'); assert.equal((await client.fetchMe()).player.id, 'p1'); await ruhe(); assert.deepEqual(paar(), [gueltig, `r${nr}`]); assert.equal(raus, 0); });
for (const l of ['erneuern-weg', 'erneuern-voll']) await test(`Stoerung beim Erneuern (${l}): angemeldet bleiben, danach geht es weiter`, async () => {
  await neu(l); await assert.rejects(client.fetchMe()); await ruhe(); assert.equal(raus, 0); assert.deepEqual(paar(), ['alt', 'r1']); lage = 'gut'; assert.equal((await client.fetchMe()).player.id, 'p1'); });
await test('Server lehnt ab: abmelden und Speicher leeren', async () => { await neu('abgelaufen'); await assert.rejects(client.fetchMe()); await ruhe(); assert.equal(raus, 1); assert.deepEqual(paar(), [undefined, undefined]); });
await test('Abmelden waehrend des Erneuerns bleibt abgemeldet', async () => { await neu('langsam'); freigeben = null; const p = assert.rejects(client.fetchMe()); await bis(() => freigeben); client.clearTokens(); freigeben(); await p; await ruhe(); assert.deepEqual(paar(), [undefined, undefined]); });
await test('viele Abrufe gleichzeitig erneuern nur einmal', async () => { await neu('gut'); const vorher = nr; await Promise.all(Array.from({ length: 8 }, () => client.fetchMe())); assert.equal(nr, vorher + 1); });

await test('App-Start ohne Server: Spielwerte laden beim naechsten Versuch', async () => { await neu('weg'); const s = useAppStore; await s.getState().initConfig(); assert.equal(s.getState().config, null); assert.ok(s.getState().configError); lage = 'gut'; await s.getState().initConfig(); assert.ok(s.getState().config); assert.equal(s.getState().configError, null); });
const start = async (l) => { await neu(l); const s = useAppStore; client.setOnAuthFailure(() => s.getState().logout()); s.setState({ token: null, player: null, authBootstrapping: true, loginError: null }); await s.getState().tryAutoLogin(); await ruhe(); return s.getState(); };
for (const l of ['weg', 'voll', 'kaputt', 'erneuern-weg']) await test(`App-Start bei Stoerung (${l}): nicht abmelden, neuer Versuch klappt`, async () => {
  let s = await start(l); assert.equal(s.authBootstrapping, true); assert.ok(s.loginError); assert.deepEqual(paar(), ['alt', 'r1']);
  lage = 'gut'; await s.tryAutoLogin(); s = useAppStore.getState(); assert.equal(s.authBootstrapping, false); assert.equal(s.loginError, null); assert.equal(s.player.id, 'p1'); });
for (const l of ['abgelaufen', 'geloescht']) await test(`App-Start, Server lehnt ab (${l}): Anmelden-Bildschirm`, async () => { const s = await start(l); assert.equal(s.token, null); assert.equal(s.authBootstrapping, false); assert.equal(s.loginError, null); assert.deepEqual(paar(), [undefined, undefined]); });
await test('App-Start ohne gespeicherte Anmeldung: Anmelden-Bildschirm, kein Abruf', async () => { client.clearTokens(); await ruhe(); lage = 'gut'; abrufe = 0; useAppStore.setState({ token: null, player: null, authBootstrapping: true }); await useAppStore.getState().tryAutoLogin(); assert.equal(useAppStore.getState().authBootstrapping, false); assert.equal(abrufe, 0); });
await test('bekannter Spieler: nach Ablauf und Neustart zuerst "Anmelden"', async () => { await neu('abgelaufen'); await assert.rejects(client.fetchMe()); await ruhe(); assert.deepEqual(paar(), [undefined, undefined]); assert.equal(fach.get('vw_known'), '1'); await client.loadStoredTokens(); assert.equal(client.hasAccount(), true); });
server.close(); setTimeout(() => process.exit(), 50).unref();
