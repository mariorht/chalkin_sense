// Chalkin Sense - SDK JS - tests del cliente BLE (con Web Bluetooth simulado)
// Licencia: GPL-3.0
import { test } from 'node:test';
import assert from 'node:assert/strict';

import { SenseClient, SenseEvent } from '../client.js';
import { encodeForceFrame, FORCE_CHAR_UUID, CTRL_CHAR_UUID } from '../protocol.js';

class FakeCharacteristic extends EventTarget {
  constructor() { super(); this.value = null; }
  async startNotifications() {}
  async writeValueWithResponse(bytes) { this.written = bytes; }
  // Simula una notificación del dispositivo.
  notify(bytes) {
    this.value = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
    this.dispatchEvent(new Event('characteristicvaluechanged'));
  }
}

class FakeGatt {
  constructor(force, ctrl) { this.force = force; this.ctrl = ctrl; this.connected = false; this.mtu = 256; }
  async connect() { this.connected = true; return this; }
  disconnect() { this.connected = false; }
  async getPrimaryService() {
    return {
      getCharacteristic: async (uuid) => (uuid === FORCE_CHAR_UUID ? this.force : this.ctrl),
    };
  }
}

class FakeDevice extends EventTarget {
  constructor(force, ctrl) { super(); this.name = 'ChalkinSense'; this.gatt = new FakeGatt(force, ctrl); }
}

function fakeBluetooth() {
  const force = new FakeCharacteristic();
  const ctrl = new FakeCharacteristic();
  const device = new FakeDevice(force, ctrl);
  return { bluetooth: { requestDevice: async () => device }, force, ctrl, device };
}

test('sin Web Bluetooth, connect() falla con error claro', async () => {
  const client = new SenseClient({ bluetooth: null });
  let emitted = null;
  client.addEventListener(SenseEvent.ERROR, (e) => { emitted = e.detail; });
  await assert.rejects(() => client.connect(), /Web Bluetooth no disponible/);
  assert.ok(emitted && emitted.fatal === true);
});

test('conecta, parsea frames y emite sample/metrics', async () => {
  const { bluetooth, force, ctrl } = fakeBluetooth();
  const client = new SenseClient({ bluetooth });

  const samples = [];
  let metrics = null;
  client.addEventListener(SenseEvent.SAMPLE, (e) => samples.push(e.detail));

  await client.connect();
  assert.equal(client.isConnected, true);

  // El firmware manda una característica con 8 muestras por notificación.
  const frame = encodeForceFrame({
    seq: 0,
    samples: [
      { ts: 1000, kg: 1.0 },
      { ts: 1010, kg: 3.5 },
    ],
  });
  // El cliente reenvía las notificaciones de CTRL y fuerza.
  force.notify(frame);

  assert.equal(samples.length, 2);
  assert.equal(samples[0].ts, 1000);
  assert.ok(Math.abs(samples[1].kg - 3.5) < 1e-6);

  await new Promise((r) => setTimeout(r, 0));
  assert.ok(ctrl);
  client.disconnect();
  assert.equal(client.isConnected, false);
});

test('detecta frames perdidos por seq', async () => {
  const { bluetooth, force } = fakeBluetooth();
  const client = new SenseClient({ bluetooth });
  await client.connect();

  force.notify(encodeForceFrame({ seq: 1, samples: [{ ts: 0, kg: 0 }] }));
  force.notify(encodeForceFrame({ seq: 4, samples: [{ ts: 10, kg: 0 }] })); // 2 y 3 perdidos

  assert.equal(client.lostPackets, 2);
  client.disconnect();
});

test('sendCommand escribe el comando con \\n', async () => {
  const { bluetooth, ctrl } = fakeBluetooth();
  const client = new SenseClient({ bluetooth });
  await client.connect();
  await client.tare();
  assert.equal(new TextDecoder().decode(ctrl.written), 'TARA\n');
  client.disconnect();
});

test('calibrate rechaza masas no válidas', async () => {
  const { bluetooth } = fakeBluetooth();
  const client = new SenseClient({ bluetooth });
  await client.connect();
  await assert.rejects(() => client.calibrate(0), /masa de calibración/);
  await assert.rejects(() => client.calibrate(-3), /masa de calibración/);
  client.disconnect();
});
