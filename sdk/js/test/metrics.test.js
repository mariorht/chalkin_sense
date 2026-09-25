// Chalkin Sense - SDK JS - tests de la capa de métricas
// Licencia: GPL-3.0
import { test } from 'node:test';
import assert from 'node:assert/strict';

import {
  Metrics,
  PULL_THRESHOLD_KG,
  WINDOW_MS,
} from '../metrics.js';

test('sin superar el umbral no hay pull', () => {
  const m = new Metrics();
  let snap;
  for (let i = 0; i < 10; i++) snap = m.addSample(i * 10, 0.5);
  assert.equal(snap.active, false);
  assert.equal(snap.tutS, 0);
  assert.equal(snap.peakKg, 0.5);
});

test('detección de pull por umbral y TUT', () => {
  const m = new Metrics();
  let snap = m.addSample(0, PULL_THRESHOLD_KG + 0.1);
  assert.equal(snap.active, true);
  snap = m.addSample(100, PULL_THRESHOLD_KG + 0.1);
  assert.ok(Math.abs(snap.tutS - 0.1) < 1e-9, `tut=${snap.tutS}`);
});

test('peak es el máximo de la ventana', () => {
  const m = new Metrics();
  m.addSample(0, 1.0);
  m.addSample(10, 25.0);
  const snap = m.addSample(20, 2.0);
  assert.ok(Math.abs(snap.peakKg - 25.0) < 1e-9);
});

test('media de la ventana', () => {
  const m = new Metrics();
  m.addSample(0, 2);
  m.addSample(10, 4);
  const snap = m.addSample(20, 6);
  assert.ok(Math.abs(snap.meanKg - 4.0) < 1e-9, `mean=${snap.meanKg}`);
});

test('RFD se mide solo en los primeros 200 ms', () => {
  const m = new Metrics();
  let snap;
  // 0..200 ms subiendo 0.1 kg cada 10 ms  ->  10 kg/s
  for (let t = 0; t <= 200; t += 10) {
    snap = m.addSample(t, 3.0 + (t / 10) * 0.1);
  }
  assert.ok(Math.abs(snap.rfdKgS - 10.0) < 1e-6, `rfd=${snap.rfdKgS}`);

  // Pasados los 200 ms la pendiente ya no cuenta para el RFD.
  snap = m.addSample(500, 40.0);
  assert.ok(Math.abs(snap.rfdKgS - 10.0) < 1e-6, `rfd tras 200ms=${snap.rfdKgS}`);
});

test('pullEnd al bajar de 1.0 kg y reinicio de la actividad', () => {
  const m = new Metrics();
  m.addSample(0, 3.0);
  m.addSample(100, 10.0);
  const snap = m.addSample(200, 0.5);

  assert.ok(snap.pullEnded, 'debe emitirse pullEnd');
  assert.ok(Math.abs(snap.pullEnded.tutS - 0.1) < 1e-9, `tut=${snap.pullEnded.tutS}`);
  assert.ok(Math.abs(snap.pullEnded.durationS - 0.2) < 1e-9, `dur=${snap.pullEnded.durationS}`);
  assert.ok(Math.abs(snap.pullEnded.peakKg - 10.0) < 1e-9);
  assert.equal(snap.active, false);
  assert.equal(snap.tutS, 0);
});

test('reinicio de timestamp limpia la ventana', () => {
  const m = new Metrics();
  m.addSample(1000, 5);
  m.addSample(1010, 5);
  assert.equal(m.samples.length, 2);
  const snap = m.addSample(0, 5); // el contador retrocede
  assert.equal(m.samples.length, 1);
  assert.equal(snap.sampleCount, 1);
});

test('la ventana de 6 s descarta muestras antiguas', () => {
  const m = new Metrics();
  for (let t = 0; t <= 7000; t += 100) m.addSample(t, 1);
  const snap = m.get();
  assert.ok(snap.durationS <= WINDOW_MS / 1000 + 0.11, `dur=${snap.durationS}`);
});

test('lostPackets se acumula', () => {
  const m = new Metrics();
  m.addSample(0, 1);
  m.addLostPackets(3);
  m.addLostPackets(2);
  assert.equal(m.get().lostPackets, 5);
});

test('rateHz mide la tasa efectiva de la ventana', () => {
  const m = new Metrics();
  for (let i = 0; i <= 100; i++) m.addSample(i * 10, 1); // 10 ms -> 100 Hz
  assert.ok(Math.abs(m.get().rateHz - 100) < 1, `rate=${m.get().rateHz}`);
});

test('rateHz es 0 con una sola muestra', () => {
  const m = new Metrics();
  m.addSample(0, 1);
  assert.equal(m.get().rateHz, 0);
});
