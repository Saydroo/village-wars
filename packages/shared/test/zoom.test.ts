import { test } from 'node:test';
import assert from 'node:assert/strict';
import { ZOOM_DEFAULT, ZOOM_MAX, ZOOM_MIN, clampZoom, fitZoom, zoomAround } from '../src/index';

test('clampZoom: Standardgrenzen und eigene Grenzen', () => {
  assert.equal(clampZoom(0.1), ZOOM_MIN);
  assert.equal(clampZoom(9), ZOOM_MAX);
  assert.equal(clampZoom(0.1, 0.3, 2), 0.3);
  assert.equal(clampZoom(9, 0.3, 2), 2);
  assert.equal(clampZoom(Number.NaN, 0.3, 2), ZOOM_DEFAULT);
});

test('zoomAround: Weltpunkt unter dem Fixpunkt bleibt stehen, auch an der Grenze', () => {
  const cam = { x: 40, y: -25 };
  const focus = { x: 180, y: 300 };
  const before = { x: (focus.x - cam.x) / 1, y: (focus.y - cam.y) / 1 };
  for (const target of [0.35, 1.7, 5]) {
    const r = zoomAround(cam, 1, target, focus, { min: 0.3, max: 2 });
    assert.equal(r.zoom, Math.min(2, target));
    assert.ok(Math.abs((focus.x - r.cam.x) / r.zoom - before.x) < 1e-9);
    assert.ok(Math.abs((focus.y - r.cam.y) / r.zoom - before.y) < 1e-9);
  }
});

test('fitZoom: ganzes Dorf passt mit Rand ins Bild und sinkt mit dem Wachstum', () => {
  const vp = { width: 400, height: 600 };
  const small = { minX: -300, maxX: 300, minY: 0, maxY: 500 };
  const big = { minX: -600, maxX: 600, minY: 0, maxY: 1000 };
  const z = fitZoom(small, vp, 20);
  assert.equal(z, 360 / 600);
  assert.ok(z * 600 <= 360 && z * 500 <= 560);
  assert.ok(fitZoom(big, vp, 20) < z);
  assert.equal(fitZoom({ minX: 0, maxX: 0, minY: 0, maxY: 0 }, vp), ZOOM_DEFAULT);
});
