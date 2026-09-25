// Chalkin Sense - SDK JS - smoke test del cliente de prueba (app/index.html)
// Licencia: GPL-3.0
//
// Carga el módulo del cliente de prueba en Node con un DOM y un Web Bluetooth
// simulados, y comprueba que importa el SDK, conecta y pinta las métricas.
// No requiere navegador ni hardware.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';

import { encodeForceFrame, PROTOCOL_VERSION } from '../protocol.js';

// ---------- DOM simulado ----------
class FakeEl {
  constructor(id = '') {
    this.id = id;
    this.textContent = '';
    this.className = '';
    this.disabled = false;
    this.value = '';
    this.dataset = {};
    this.children = [];
    this._listeners = {};
  }
  addEventListener(type, cb) { (this._listeners[type] ||= []).push(cb); }
  dispatch(type, ev = { target: this }) {
    return (this._listeners[type] || []).map((cb) => cb(ev));
  }
  prepend(child) { if (child) this.children.unshift(child.textContent); }
  getContext() {
    return new Proxy({}, { get: (_t, prop) => (prop === 'canvas' ? this : () => {}), set: () => true });
  }
}

const html = fs.readFileSync(new URL('../../../app/index.html', import.meta.url), 'utf8');

const elements = new Map();
const el = (id) => { if (!elements.has(id)) elements.set(id, new FakeEl(id)); return elements.get(id); };

// Botones con data-cmd (uno por cada valor presente en el HTML).
const buttons = [...html.matchAll(/data-cmd="([^"]+)"/g)].map((m) => {
  const b = new FakeEl();
  b.dataset.cmd = m[1];
  return b;
});

Object.assign(globalThis, {
  window: { isSecureContext: true },
  location: { href: 'http://localhost:8000/app/' },
  requestAnimationFrame: () => 0,
  document: {
    getElementById: el,
    createElement: () => new FakeEl(),
    querySelectorAll: (sel) => (sel === '[data-cmd]' ? buttons : []),
  },
});

// ---------- Web Bluetooth simulado ----------
class FakeCharacteristic extends EventTarget {
  async startNotifications() {}
  async writeValueWithResponse(bytes) { this.written = bytes; }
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
    return { getCharacteristic: async (uuid) => (uuid.endsWith('e60') ? this.force : this.ctrl) };
  }
}
class FakeDevice extends EventTarget {
  constructor(force, ctrl) { super(); this.name = 'ChalkinSense'; this.gatt = new FakeGatt(force, ctrl); }
}

const fakeForce = new FakeCharacteristic();
const fakeCtrl = new FakeCharacteristic();
const fakeDevice = new FakeDevice(fakeForce, fakeCtrl);

Object.defineProperty(globalThis, 'navigator', {
  value: { bluetooth: { requestDevice: async () => fakeDevice } },
  configurable: true,
  writable: true,
});

// ---------- Carga el módulo de la app (reescribiendo el import del SDK) ----------
const sdkUrl = new URL('../index.js', import.meta.url).href;
let code = html.match(/<script type="module">([\s\S]*?)<\/script>/)[1];
assert.ok(code.includes("'../sdk/js/index.js'"), 'la app debe importar el SDK');
code = code.replace("'../sdk/js/index.js'", JSON.stringify(sdkUrl));
await import('data:text/javascript,' + encodeURIComponent(code));

// ---------- Tests ----------
test('la app arranca e importa el SDK', () => {
  const logText = el('log').children.join('\n');
  assert.match(logText, new RegExp(`SDK ${PROTOCOL_VERSION.replace(/\./g, '\\.')}`));
  assert.match(logText, /Web Bluetooth: true/);
});

test('conecta y pinta las métricas con datos BLE', async () => {
  await Promise.all(el('btnConnect').dispatch('click'));

  const logText = el('log').children.join('\n');
  assert.match(logText, /Conectado a ChalkinSense/);
  assert.equal(el('btnConnect').disabled, true);
  assert.equal(el('btnDisconnect').disabled, false);

  fakeForce.notify(encodeForceFrame({
    seq: 0,
    samples: [{ ts: 1000, kg: 1.0 }, { ts: 1010, kg: 3.5 }],
  }));

  assert.equal(el('cur').textContent, '3.5 kg');
  assert.equal(el('peak').textContent, '3.5 kg');
  assert.equal(el('mean').textContent, '2.3 kg');   // (1.0 + 3.5) / 2
  assert.equal(el('rate').textContent, '100 Hz');   // 10 ms entre muestras
  assert.equal(el('lost').textContent, '0');
});

test('detecta paquetes perdidos y los muestra', () => {
  fakeForce.notify(encodeForceFrame({ seq: 3, samples: [{ ts: 1020, kg: 2.0 }] }));
  assert.equal(el('lost').textContent, '2');
  assert.match(el('log').children.join('\n'), /Paquetes perdidos: \+2/);
});

test('muestra la calibración recibida por control', () => {
  fakeCtrl.notify(new TextEncoder().encode('zero=0.0 scale=1000.0'));
  assert.equal(el('calinfo').textContent, 'Calibración: zero=0.0 · scale=1000.0');
});

test('desconecta y restaura los botones', async () => {
  await el('btnDisconnect').dispatch('click');
  assert.equal(el('btnConnect').disabled, false);
  assert.equal(el('btnDisconnect').disabled, true);
});
