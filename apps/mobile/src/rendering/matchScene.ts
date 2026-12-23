import {
  BlendMode, ClipOp, FilterMode, MipmapMode, PaintStyle, Skia, StrokeCap, StrokeJoin,
  type SkCanvas, type SkFont, type SkImage, type SkPaint, type SkPath, type SkPicture,
} from '@shopify/react-native-skia';

/**
 * SZENE DER GEGNERSUCHE (Bildschirmraum, UI-Thread, alles in EINER Aufnahme je Uhr-Schritt):
 * Der Späher treibt im Ballon über das Meer, das Fernrohr prüft die Inseln darunter. Ist ein Gegner
 * da, rast die Kamera zu seiner Insel, danach prallen beide Banner aufeinander, und ein
 * Wolkenvorhang gibt das gegnerische Dorf frei.
 *
 * Jede Bewegung ist geschlossen über die Zeit gerechnet: `t` = Uhr, `u` = Zeit seit Beginn des Abschnitts (ms).
 */
export const STAGE = { search: 0, found: 1, versus: 2, close: 3, open: 4 } as const;
export type StageName = keyof typeof STAGE;
/** Dauer der Abschnitte in ms (Suche = Mindestdauer, damit sie nicht nur aufblitzt). */
export const STAGE_MS = { search: 2600, found: 1700, versus: 3200, close: 460, open: 700 } as const;

export interface SceneImages {
  back: SkImage; scout: SkImage; front: SkImage; flame: SkImage; ring: SkImage;
  clouds: SkImage[]; bannerOwn: SkImage; bannerFoe: SkImage; swords: SkImage;
  townOwn: SkImage; townFoe: SkImage | null;
}

export interface SceneKit {
  w: number; h: number;
  img: SceneImages;
  /** Inseln mit Dörfern, aufgenommen in 1000 Einheiten Breite; `ratio` = Breite / Höhe. */
  islands: { pic: SkPicture; ratio: number }[];
  foe: { pic: SkPicture; ratio: number } | null;
  p: Record<'image' | 'sea' | 'patch' | 'wave' | 'shade' | 'ringGold' | 'ray' | 'own' | 'foe' | 'ownRay' | 'foeRay' | 'edge' | 'edgeDark' | 'edgeLight' | 'curtain' | 'spark' | 'sparkLine' | 'flash' | 'glow' | 'text' | 'textLine', SkPaint>;
  wavePath: SkPath; star: SkPath; rays: SkPath;
  ownHalf: SkPath; foeHalf: SkPath; edgePath: SkPath;
  font: SkFont | null;
  vsWidth: number;
}

/** Schräge der Trennlinie: links tiefer, rechts höher (Anteil der Höhe). */
export const SPLIT = { left: 0.555, right: 0.445 } as const;
/** Mitte der beiden Banner und Breite (Anteile der Bildschirmgröße). */
export const BANNER = { ownX: 0.285, foeX: 0.715, width: 0.53, ownY: 0.235, foeY: 0.775 } as const;
const LANES = [0.4, 0.64, 0.46, 0.6];
const SIZES = [0.6, 0.55, 0.64, 0.57];
const SLANT = 0.34;

export function makeSceneKit(w: number, h: number, img: SceneImages, islands: SceneKit['islands'], foe: SceneKit['foe'], font: SkFont | null, sea: { sea: string; seaLight: string; wave: string }): SceneKit {
  const paint = (color: string, line = 0, alpha = 1): SkPaint => {
    const p = Skia.Paint();
    p.setAntiAlias(true);
    p.setColor(Skia.Color(color));
    p.setAlphaf(alpha);
    if (line > 0) {
      p.setStyle(PaintStyle.Stroke);
      p.setStrokeWidth(line);
      p.setStrokeCap(StrokeCap.Round);
      p.setStrokeJoin(StrokeJoin.Round);
    }
    return p;
  };
  const path = (d: string) => Skia.Path.MakeFromSVGString(d)!;
  const yl = SPLIT.left * h, yr = SPLIT.right * h;
  // Strahlenkranz: 12 Keile um den Ursprung
  let rays = '';
  for (let i = 0; i < 12; i++) {
    const a = (i / 12) * Math.PI * 2, b = a + Math.PI / 12, r = 1.3 * h;
    rays += `M0 0 L${(Math.cos(a) * r).toFixed(1)} ${(Math.sin(a) * r).toFixed(1)} L${(Math.cos(b) * r).toFixed(1)} ${(Math.sin(b) * r).toFixed(1)} Z `;
  }
  let star = '';
  for (let i = 0; i < 10; i++) {
    const a = -Math.PI / 2 + (i * Math.PI) / 5, r = i % 2 ? 0.44 : 1;
    star += `${i ? 'L' : 'M'}${(Math.cos(a) * r).toFixed(3)} ${(Math.sin(a) * r).toFixed(3)} `;
  }
  const glow = paint('#FFC04A', 0, 0.3);
  glow.setBlendMode(BlendMode.Screen);
  return {
    w, h, img, islands, foe, font,
    vsWidth: font ? font.measureText('VS').width : 0,
    p: {
      image: paint('#FFFFFF'),
      sea: paint(sea.sea), patch: paint(sea.seaLight), wave: paint(sea.wave, 2.4, 0.75),
      shade: paint('#0D1D40', 0, 0.22), ringGold: paint('#FFE9A8', 3), ray: paint('#FFE48A', 0, 0.5),
      own: paint('#1C4282'), ownRay: paint('#2A5AA0', 0, 0.75), foe: paint('#7E1F22'), foeRay: paint('#A32F2B', 0, 0.75),
      edgeDark: paint('#4A2A08', 17), edge: paint('#F7BE3B', 11), edgeLight: paint('#FFF0B4', 3),
      curtain: paint('#EAF0FE'), spark: paint('#FFD766'), sparkLine: paint('#8A4A0A', 0.18), flash: paint('#FFFFFF'), glow,
      text: paint('#FFFFFF'), textLine: paint('#132B5C', 7),
    },
    wavePath: path('M-13 3 Q-6.5 -5 0 -5 Q6.5 -5 13 3'),
    star: path(star + 'Z'),
    rays: path(rays),
    ownHalf: path(`M-20 -20 L${w + 20} -20 L${w + 20} ${yr} L-20 ${yl} Z`),
    foeHalf: path(`M-20 ${h + 20} L${w + 20} ${h + 20} L${w + 20} ${yr} L-20 ${yl} Z`),
    edgePath: path(`M-30 ${yl + 3} L${w + 30} ${yr - 3}`),
  };
}

const clamp01 = (x: number) => {
  'worklet';
  return x < 0 ? 0 : x > 1 ? 1 : x;
};
const smooth = (a: number, b: number, x: number) => {
  'worklet';
  const k = clamp01((x - a) / (b - a));
  return k * k * (3 - 2 * k);
};
const easeOut = (x: number) => {
  'worklet';
  const k = 1 - clamp01(x);
  return 1 - k * k * k;
};
const easeInOut = (x: number) => {
  'worklet';
  const k = clamp01(x);
  return k < 0.5 ? 4 * k * k * k : 1 - Math.pow(2 - 2 * k, 3) / 2;
};
/** Schießt kurz über das Ziel hinaus und federt zurück. */
const pop = (x: number) => {
  'worklet';
  const k = clamp01(x) - 1;
  return 1 + 2.7 * k * k * k + 1.7 * k * k;
};
const frac = (x: number) => {
  'worklet';
  return x - Math.floor(x);
};

/** Bild mit Mitte (x, y) und Breite w. */
function put(c: SkCanvas, im: SkImage, x: number, y: number, w: number, p: SkPaint): void {
  'worklet';
  const h = (w * im.height()) / im.width();
  c.drawImageRectOptions(im, { x: 0, y: 0, width: im.width(), height: im.height() }, { x: x - w / 2, y: y - h / 2, width: w, height: h }, FilterMode.Linear, MipmapMode.None, p);
}

function putIsland(c: SkCanvas, isl: { pic: SkPicture; ratio: number }, x: number, y: number, w: number): void {
  'worklet';
  c.save();
  c.translate(x - w / 2, y - w / isl.ratio / 2);
  c.scale(w / 1000, w / 1000);
  c.drawPicture(isl.pic);
  c.restore();
}

/** Goldene Sterne fliegen vom Punkt weg. */
function burst(c: SkCanvas, k: SceneKit, x: number, y: number, u: number, n: number, reach: number): void {
  'worklet';
  if (u < 0 || u > 800) return;
  const e = easeOut(u / 800);
  const s = 13 * (1 - (u / 800) * (u / 800));
  for (let i = 0; i < n; i++) {
    const a = (i / n) * Math.PI * 2 + 0.3 * Math.sin(i * 5.1);
    const r = reach * (0.55 + 0.45 * frac(i * 0.618)) * e;
    c.save();
    c.translate(x + Math.cos(a) * r, y + Math.sin(a) * r + 46 * (u / 800) * (u / 800));
    c.rotate(u * 0.4 * (i % 2 ? 1 : -1) + i * 40, 0, 0);
    const q = s * (0.7 + 0.5 * frac(i * 0.37));
    c.scale(q, q);
    c.drawPath(k.star, k.p.spark);
    c.drawPath(k.star, k.p.sparkLine);
    c.restore();
  }
}

/** Meer, Inseln, Fernrohr und Ballon; `run` = zurückgelegter Weg, `dive` 0..1 = Flug zur Insel des Gegners. */
function drawSea(c: SkCanvas, k: SceneKit, t: number, run: number, dive: number, landed: number): void {
  'worklet';
  const { w, h, p } = k;
  const jump = dive * 1.7 * h;
  const way = run + jump;
  c.drawRect({ x: 0, y: 0, width: w, height: h }, p.sea);
  // Helle Flecken und Wellenbögen ziehen mit dem Meer
  for (let i = 0; i < 7; i++) {
    const y = frac(i * 0.281 + (way * 0.9) / (h * 1.5)) * h * 1.5 - 0.25 * h;
    const x = frac(i * 0.618 + 0.1) * w * 1.2 - 0.1 * w - (y - h / 2) * SLANT;
    const rx = w * (0.17 + 0.09 * frac(i * 0.37)) * (1 + 0.05 * Math.sin(t / 900 + i));
    c.drawOval({ x: x - rx, y: y - rx * 0.36, width: rx * 2, height: rx * 0.72 }, p.patch);
  }
  for (let i = 0; i < 26; i++) {
    const y = frac(i * 0.3819 + (way * 0.9) / (h * 1.2)) * h * 1.2 - 0.1 * h;
    const x = frac(i * 0.7548 + 0.31) * w * 1.3 - 0.15 * w - (y - h / 2) * SLANT;
    const s = Math.sin(Math.PI * frac(t / 2900 + i * 0.137));
    if (s < 0.15) continue;
    c.save();
    c.translate(x, y);
    c.scale(s * 1.1, 0.6 + 0.4 * s);
    c.drawPath(k.wavePath, p.wave);
    c.restore();
  }
  // Inselreihe: läuft endlos; beim Sprung zum Gegner fliegt sie aus dem Bild
  const span = 1.5 * h;
  let sx = 0.15 * (w * 0.5 + 0.12 * w * Math.sin(t / 1700)), sy = 0.15 * (0.635 * h + 12 * Math.sin(t / 1300)), sum = 0.15, lock = 0;
  for (let i = 0; i < k.islands.length; i++) {
    const y = frac(i / k.islands.length + 0.21 + (run * 0.9) / span) * span - 0.25 * h + jump * 0.9;
    const x = LANES[i % 4]! * w - (y - 0.62 * h) * SLANT;
    if (y < 1.2 * h) putIsland(c, k.islands[i]!, x, y + 2 * Math.sin(t / 1100 + i * 2), w * SIZES[i % 4]!);
    const f = smooth(0.49, 0.58, y / h) * (1 - smooth(0.67, 0.76, y / h)) * (1 - smooth(0, 0.15, dive));
    sx += x * f;
    sy += y * f;
    sum += f;
    lock = Math.max(lock, f);
  }
  const foeX = 0.5 * w, foeY = 0.64 * h;
  if (k.foe && dive > 0) {
    const y = foeY - (1 - dive) * 1.53 * h;
    if (landed > 0) {
      c.save();
      c.translate(foeX, foeY);
      c.scale(0.42 * pop(landed / 420), 0.42 * pop(landed / 420));
      c.rotate(t / 60, 0, 0);
      p.ray.setAlphaf(0.5 * (1 - 0.35 * smooth(700, 1600, landed)));
      c.drawPath(k.rays, p.ray);
      c.restore();
    }
    putIsland(c, k.foe, foeX - (y - foeY) * SLANT, y, w * 0.8 * (1 + 0.05 * Math.sin(Math.PI * clamp01(landed / 300))));
  }
  // Hohe Wolken zwischen Meer und Ballon
  for (let i = 0; i < 3; i++) {
    const y = frac(i * 0.37 + 0.12 + (run * 1.25) / (h * 1.7)) * h * 1.7 - 0.3 * h + jump * 1.3;
    if (y > 1.25 * h) continue;
    const x = frac(i * 0.55 + 0.05) * w * 1.1 - 0.05 * w - (y - h / 2) * 0.42;
    p.image.setAlphaf(0.92);
    put(c, k.img.clouds[i % 3]!, x, y, w * (0.46 + 0.1 * (i % 2)), p.image);
  }
  p.image.setAlphaf(1);
  // Fernrohr: folgt der Insel, die gerade durchs Bild zieht
  const g = clamp01(dive * 1.6);
  const rx = (sx / sum) * (1 - g) + foeX * g, ry = (sy / sum) * (1 - g) + foeY * g;
  const hit = landed > 0 ? Math.max(0, 1 - landed / 260) : 0;
  const size = w * (0.6 + 0.1 * g + 0.012 * Math.sin(t / 380) + 0.14 * hit);
  const r = size * 0.415;
  c.drawDRRect(
    { rect: { x: -2 * w, y: -h, width: 5 * w, height: 3 * h }, rx: 0, ry: 0 },
    { rect: { x: rx - r, y: ry - r, width: 2 * r, height: 2 * r }, rx: r, ry: r },
    p.shade,
  );
  const seek = frac(t / 1500);
  if (lock > 0.5 && dive === 0) {
    p.ringGold.setAlphaf((1 - seek) * 0.9 * lock);
    c.drawCircle(rx, ry, r * (0.25 + 0.72 * seek), p.ringGold);
  }
  c.save();
  c.translate(rx, ry);
  c.rotate(5 * Math.sin(t / 900) * (1 - g) + 45 * easeOut(landed / 300) * (landed > 0 ? 1 : 0), 0, 0);
  put(c, k.img.ring, 0, 0, size, p.image);
  c.restore();
  if (landed > 0) burst(c, k, foeX, foeY, landed, 18, 0.62 * w);
}

function drawBalloon(c: SkCanvas, k: SceneKit, t: number, lift: number): void {
  'worklet';
  const { w, h, p } = k;
  const bh = Math.min(0.375 * h, 0.86 * w);
  const bw = (bh * k.img.back.width()) / k.img.back.height();
  // Alle 4 s ein Feuerstoß, der Ballon steigt dabei ein Stück
  const f = frac(t / 4200);
  const fire = f < 0.26 ? Math.sin((Math.PI * f) / 0.26) : 0;
  const rise = Math.sin(((f - 0.13) * Math.PI) / 0.87) * 7;
  const x = 0.5 * w + 9 * Math.sin(t / 2300), y = 0.315 * h - 8 * Math.sin(t / 1500) - Math.max(0, rise) - lift * 0.75 * h;
  if (y < -0.4 * h) return;
  c.save();
  c.translate(x, y);
  c.rotate(1.7 * Math.sin(t / 2100 + 0.6), 0, -bh * 0.3);
  if (fire > 0.05) {
    const fw = bh * 0.075 * (0.85 + 0.15 * Math.sin(t / 45));
    const fh = fw * 1.6 * (0.5 + 0.8 * fire);
    c.drawImageRectOptions(k.img.flame, { x: 0, y: 0, width: k.img.flame.width(), height: k.img.flame.height() }, { x: -fw / 2, y: bh * 0.098 - fh, width: fw, height: fh }, FilterMode.Linear, MipmapMode.None, p.image);
  }
  put(c, k.img.back, 0, 0, bw, p.image);
  if (fire > 0.05) {
    p.glow.setAlphaf(0.34 * fire);
    c.drawOval({ x: -bw * 0.2, y: -bh * 0.09, width: bw * 0.4, height: bh * 0.12 }, p.glow);
  }
  put(c, k.img.scout, 0, -0.6 * Math.abs(Math.sin(t / 700)), bw, p.image);
  put(c, k.img.front, 0, 0, bw, p.image);
  c.restore();
}

function drawBanner(c: SkCanvas, k: SceneKit, flag: SkImage, town: SkImage | null, x: number, y: number, tilt: number): void {
  'worklet';
  const bw = BANNER.width * k.w, bh = (bw * flag.height()) / flag.width();
  c.save();
  c.translate(x, y);
  c.rotate(tilt, 0, -bh / 2);
  put(c, flag, 0, 0, bw, k.p.image);
  if (town) {
    const f = Math.min((0.47 * bw) / town.width(), (0.5 * bw) / town.height());
    const tw = town.width() * f;
    put(c, town, 0, 0.158 * bw - (town.height() * f) / 2, tw, k.p.image);
  }
  c.restore();
}

function drawVersus(c: SkCanvas, k: SceneKit, t: number, u: number): void {
  'worklet';
  const { w, h, p } = k;
  const come = easeOut(u / 300);
  const off = (1 - come) * 1.15 * w;
  const halves: [SkPath, SkPaint, SkPaint, number, number, number][] = [
    [k.ownHalf, p.own, p.ownRay, -off, BANNER.ownX * w, BANNER.ownY * h],
    [k.foeHalf, p.foe, p.foeRay, off, BANNER.foeX * w, BANNER.foeY * h],
  ];
  for (let i = 0; i < 2; i++) {
    const [shape, fill, ray, dx, bx, by] = halves[i]!;
    c.save();
    c.translate(dx, 0);
    c.clipPath(shape, ClipOp.Intersect, true);
    c.drawPath(shape, fill);
    c.translate(bx, by);
    c.rotate((i ? -1 : 1) * (t / 110), 0, 0);
    c.drawPath(k.rays, ray);
    c.restore();
  }
  if (come >= 0.98) {
    c.drawPath(k.edgePath, p.edgeDark);
    c.drawPath(k.edgePath, p.edge);
    c.drawPath(k.edgePath, p.edgeLight);
  }
  const swing = Math.sin(Math.min(1, u / 900) * Math.PI * 3) * 5 * Math.max(0, 1 - u / 900);
  drawBanner(c, k, k.img.bannerOwn, k.img.townOwn, BANNER.ownX * w - off * 1.2, BANNER.ownY * h, 1.1 * Math.sin(t / 900) + swing);
  drawBanner(c, k, k.img.bannerFoe, k.img.townFoe, BANNER.foeX * w + off * 1.2, BANNER.foeY * h, 1.1 * Math.sin(t / 1000 + 2) - swing);
  // Schwerter schlagen in die Mitte ein
  const a = clamp01((u - 260) / 190);
  if (a <= 0) return;
  const cx = w / 2, cy = h / 2, hit = u - 450;
  const beat = hit > 0 ? 1 + 0.12 * Math.max(0, 1 - hit / 200) + 0.018 * Math.sin(t / 260) : 1;
  const s = (2.6 - 1.6 * a * a) * beat;
  if (hit > 0 && hit < 420) {
    p.ringGold.setAlphaf(1 - hit / 420);
    c.drawCircle(cx, cy, 0.2 * w + 0.7 * w * easeOut(hit / 420), p.ringGold);
  }
  c.save();
  c.translate(cx, cy);
  c.scale(s, s);
  p.image.setAlphaf(a);
  const ew = 0.6 * w;
  put(c, k.img.swords, 0, 0.004 * ew, ew, p.image);
  p.image.setAlphaf(1);
  if (k.font && a === 1) {
    c.drawText('VS', -k.vsWidth / 2, 15.5, p.textLine, k.font);
    c.drawText('VS', -k.vsWidth / 2, 14, p.text, k.font);
  }
  c.restore();
  burst(c, k, cx, cy, hit, 22, 0.8 * w);
  if (hit > 0 && hit < 130) {
    p.flash.setAlphaf(0.7 * (1 - hit / 130));
    c.drawRect({ x: -20, y: -20, width: w + 40, height: h + 40 }, p.flash);
  }
}

/** Wolkenvorhang; `cover` 0 = offen, 1 = zu. */
function drawCurtain(c: SkCanvas, k: SceneKit, t: number, cover: number): void {
  'worklet';
  const { w, h, p } = k;
  if (cover <= 0) return;
  const gap = (1 - cover) * 1.05 * w;
  for (let side = -1; side <= 1; side += 2) {
    c.save();
    c.translate(side * gap, 0);
    c.drawRect(side < 0 ? { x: -w, y: 0, width: 1.52 * w, height: h } : { x: 0.48 * w, y: 0, width: 1.52 * w, height: h }, p.curtain);
    for (let j = 0; j < 9; j++) {
      const im = k.img.clouds[(j + (side > 0 ? 1 : 0)) % 3]!;
      const x = w / 2 + side * (0.2 + 0.1 * Math.sin(j * 2.3 + side)) * w + side * 3 * Math.sin(t / 400 + j);
      put(c, im, x, (j / 8) * h * 1.04, w * (0.86 + 0.16 * (j % 2)), p.image);
    }
    c.restore();
  }
}

/** Ganze Szene zur Uhr t; `stage` und `since` = Abschnitt und sein Beginn. */
export function drawMatchScene(c: SkCanvas, k: SceneKit, t: number, stage: number, since: number): void {
  'worklet';
  const u = Math.max(0, t - since);
  if (stage === STAGE.search) {
    drawSea(c, k, t, t * 0.042, 0, 0);
    drawBalloon(c, k, t, 0);
  } else if (stage === STAGE.found) {
    const dive = easeInOut(u / 620);
    drawSea(c, k, t, since * 0.042, dive, Math.max(0, u - 600));
    drawBalloon(c, k, t, 0.02 * dive);
  } else if (stage === STAGE.versus || stage === STAGE.close) {
    const v = stage === STAGE.versus ? u : 99999;
    if (v < 320) {
      drawSea(c, k, t, 0, 1, 5000);
      drawBalloon(c, k, t, 0.02);
    }
    const q = v - 450;
    c.save();
    if (q > 0 && q < 320) c.translate(Math.sin(q / 14) * 9 * (1 - q / 320), Math.cos(q / 11) * 9 * (1 - q / 320));
    drawVersus(c, k, t, v);
    c.restore();
    if (stage === STAGE.close) drawCurtain(c, k, t, easeOut(u / 430));
  } else drawCurtain(c, k, t, 1 - easeInOut(u / 680));
}
