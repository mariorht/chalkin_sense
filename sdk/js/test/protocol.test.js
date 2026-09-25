// Chalkin Sense - SDK JS - tests de la capa de protocolo
// Licencia: GPL-3.0
import { test } from 'node:test';
import assert from 'node:assert/strict';

import {
  ProtocolError,
  SAMPLES_PER_BATCH,
  decodeResponse,
  encodeCommand,
  encodeForceFrame,
  parseForceFrame,
  sequenceGap,
} from '../protocol.js';

test('trama válida con una muestra', () => {
  const bytes = encodeForceFrame({ seq: 7, samples: [{ ts: 1234, kg: 12.5 }] });
  const frame = parseForceFrame(bytes);
  assert.equal(frame.seq, 7);
  assert.equal(frame.count, 1);
  assert.equal(frame.samples.length, 1);
  assert.equal(frame.samples[0].ts, 1234);
  assert.ok(Math.abs(frame.samples[0].kg - 12.5) < 1e-6);
});

test('trama válida con varias muestras (8)', () => {
  const samples = Array.from({ length: SAMPLES_PER_BATCH }, (_, i) => ({
    ts: 1000 + i * 10,
    kg: i * 1.5,
  }));
  const frame = parseForceFrame(encodeForceFrame({ seq: 1, samples }));
  assert.equal(frame.count, SAMPLES_PER_BATCH);
  assert.equal(frame.samples.length, SAMPLES_PER_BATCH);
  assert.equal(frame.samples[7].ts, 1070);
  assert.ok(Math.abs(frame.samples[7].kg - 10.5) < 1e-6);
});

test('trama demasiado corta lanza ProtocolError', () => {
  assert.throws(() => parseForceFrame(new Uint8Array([0x01, 0x02])), ProtocolError);
});

test('trama truncada (count dice 8, faltan bytes) lanza', () => {
  const full = encodeForceFrame({
    seq: 0,
    samples: Array.from({ length: 8 }, (_, i) => ({ ts: i * 10, kg: i })),
  });
  const truncated = full.subarray(0, full.length - 8);
  assert.throws(() => parseForceFrame(truncated), ProtocolError);
});

test('count mayor que SAMPLES_PER_BATCH lanza', () => {
  const bytes = new Uint8Array(3 + SAMPLES_PER_BATCH * 8);
  const dv = new DataView(bytes.buffer);
  dv.setUint16(0, 0, true);
  dv.setUint8(2, 9);
  assert.throws(() => parseForceFrame(bytes), ProtocolError);
});

test('trama vacía (count=0) es válida', () => {
  const frame = parseForceFrame(encodeForceFrame({ seq: 3, samples: [] }));
  assert.equal(frame.seq, 3);
  assert.equal(frame.count, 0);
  assert.deepEqual(frame.samples, []);
});

test('sequenceGap detecta huecos y envueltas', () => {
  assert.equal(sequenceGap(null, 5), 0);       // primera trama
  assert.equal(sequenceGap(5, 6), 0);          // consecutivos
  assert.equal(sequenceGap(5, 8), 2);          // se perdieron 6 y 7
  assert.equal(sequenceGap(0xffff, 0), 0);     // vuelta de 16 bits
  assert.equal(sequenceGap(0xfffe, 0), 1);     // vuelta con 1 perdido
});

test('encodeCommand añade \\n y decodeResponse lo recorta', () => {
  assert.deepEqual([...encodeCommand('TARA')], [...new TextEncoder().encode('TARA\n')]);
  assert.equal(decodeResponse(encodeCommand('CAL 10')), 'CAL 10');
  // No duplica el terminador si ya lo trae.
  assert.equal(decodeResponse(encodeCommand('GETCAL\n')), 'GETCAL');
});
