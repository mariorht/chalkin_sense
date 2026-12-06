import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const SR = 48000;
const DUR = 36;
const N = SR * DUR;
const L = new Float32Array(N);
const R = new Float32Array(N);

let seed = 1234567;
const rnd = () => { seed = (seed * 1664525 + 1013904223) >>> 0; return seed / 4294967296 * 2 - 1; };

const add = (i, v, pan = 0) => {
  if (i < 0 || i >= N) return;
  const a = (pan + 1) * 0.5;
  L[i] += v * (1 - a * 0.7);
  R[i] += v * (0.3 + a * 0.7);
};

const kick = (t0, amp = 0.9) => {
  const len = 0.36 * SR;
  const s = Math.floor(t0 * SR);
  for (let k = 0; k < len; k++) {
    const t = k / SR;
    const f = 42 + 120 * Math.exp(-t * 22);
    const env = Math.exp(-t * 8.5);
    add(s + k, amp * Math.sin(2 * Math.PI * f * t) * env);
  }
};
const hat = (t0, amp = 0.14, pan = 0.3, open = false) => {
  const len = (open ? 0.16 : 0.045) * SR;
  const s = Math.floor(t0 * SR);
  for (let k = 0; k < len; k++) {
    const t = k / SR;
    const env = Math.exp(-t * (open ? 16 : 90));
    add(s + k, amp * rnd() * env, pan);
  }
};
const snare = (t0, amp = 0.42) => {
  const len = 0.17 * SR;
  const s = Math.floor(t0 * SR);
  for (let k = 0; k < len; k++) {
    const t = k / SR;
    const env = Math.exp(-t * 18);
    add(s + k, amp * (rnd() * 0.8 + Math.sin(2 * Math.PI * 185 * t) * 0.35) * env, -0.1);
  }
};
const boom = (t0, amp = 0.9) => {
  const len = 2.2 * SR;
  const s = Math.floor(t0 * SR);
  for (let k = 0; k < len; k++) {
    const t = k / SR;
    const env = Math.exp(-t * 2.6);
    add(s + k, amp * (Math.sin(2 * Math.PI * 36 * t) * 0.9 + rnd() * 0.12) * env);
  }
};
const riser = (t0, t1, amp = 0.35) => {
  const s = Math.floor(t0 * SR), e = Math.floor(t1 * SR);
  let lp = 0;
  for (let i = s; i < e; i++) {
    const u = (i - s) / (e - s);
    const n = rnd();
    const coef = 0.02 + 0.35 * u * u;
    lp += coef * (n - lp);
    const env = Math.pow(u, 2.2);
    add(i, amp * lp * env, (u - 0.5) * 1.2);
  }
};
const bass = (t0, freq, dur, amp = 0.3) => {
  const s = Math.floor(t0 * SR), len = Math.floor(dur * SR);
  let lp = 0;
  for (let k = 0; k < len; k++) {
    const t = k / SR;
    let v = 0;
    for (let h = 1; h <= 7; h++) v += Math.sin(2 * Math.PI * freq * h * t) / h;
    lp += 0.08 * (v - lp);
    const env = Math.min(1, t * 90) * Math.exp(-t * 4.5);
    add(s + k, amp * lp * env);
  }
};
const pad = (t0, t1, freqs, amp = 0.16) => {
  const s = Math.floor(t0 * SR), e = Math.floor(t1 * SR);
  const ph = [0, 0, 0];
  for (let i = s; i < e; i++) {
    const t = (i - s) / SR;
    const att = Math.min(1, t / 1.2);
    const rel = Math.min(1, (e - i) / (SR * 1.4));
    let v = 0;
    for (let f = 0; f < freqs.length; f++) {
      const w = 2 * Math.PI * freqs[f] * t;
      v += (Math.sin(w) + 0.5 * Math.sin(w * 1.004) + 0.5 * Math.sin(w * 0.996)) / 3;
    }
    add(i, amp * v * att * rel, -0.25);
    add(i, amp * v * att * rel * 0.9, 0.25);
  }
};


const pluck = (t0, freq, amp = 0.1, pan = 0) => {
  const s = Math.floor(t0 * SR), len = Math.floor(0.7 * SR);
  for (let k = 0; k < len; k++) {
    const t = k / SR;
    const env = Math.exp(-t * 8.5);
    const v = Math.sin(2 * Math.PI * freq * t)
      + 0.45 * Math.sin(4 * Math.PI * freq * t) * Math.exp(-t * 3)
      + 0.18 * Math.sin(6 * Math.PI * freq * t);
    add(s + k, amp * v * env, pan);
  }
};

// ---- arrangement ----
boom(0.05, 0.9);
riser(0.0, 1.2, 0.18);
// pulse from 0.5s, 128 bpm
const beat = 60 / 128;
for (let t = 0.5; t < 6.2; t += beat) kick(t, 0.75);
for (let t = 0.5 + beat * 0.5; t < 6.2; t += beat) hat(t, 0.12, 0.35);
for (let t = 0.5 + beat; t < 6.2; t += beat * 2) snare(t, 0.22);
// bass
const notes = [55, 55, 65.41, 49, 55, 55, 65.41, 73.42];
let bi = 0;
for (let t = 1.2; t < 6.2; t += beat / 2) { bass(t, notes[bi % notes.length], 0.22, 0.22); bi++; }
riser(5.0, 6.2, 0.4);
boom(6.2, 1.0);
// explosion: sparse kicks
for (let t = 6.7; t < 10.8; t += beat * 2) kick(t, 0.55);
for (let t = 6.9; t < 10.8; t += beat / 2) hat(t, 0.09, -0.35);
bass(6.8, 41.2, 1.8, 0.28);
bass(8.6, 49, 1.8, 0.24);
boom(11.05, 0.7);
// pcb
for (let t = 11.2; t < 14.6; t += beat / 2) hat(t, 0.08, 0.4);
for (let t = 11.2; t < 14.6; t += beat) kick(t, 0.5);
bass(11.2, 55, 1.4, 0.24); bass(12.6, 65.41, 1.4, 0.22);
boom(14.65, 0.6);
// button
for (let t = 14.8; t < 18.4; t += beat) kick(t, 0.55);
for (let t = 14.8; t < 18.4; t += beat / 4) hat(t, 0.06, (t % 1 < 0.5) ? 0.4 : -0.4);
bass(14.8, 49, 1.6, 0.22); bass(16.2, 43.65, 1.6, 0.22);
riser(17.4, 18.4, 0.3);
boom(14.4, 0.8);
snare(15.02, 0.34);
boom(19.9, 0.85);
// specs
for (let t = 20.2; t < 25.2; t += beat) kick(t, 0.6);
for (let t = 20.2; t < 25.2; t += beat / 2) hat(t, 0.1, 0.2);
for (let t = 20.2 + beat; t < 25.2; t += beat * 2) snare(t, 0.3);
bass(20.2, 55, 1.8, 0.26); bass(22.0, 65.41, 1.8, 0.24); bass(23.8, 73.42, 1.6, 0.22);
riser(24.4, 25.3, 0.35);
boom(25.3, 0.95);
// app Android: pulso más brillante y arpegio
for (let t = 25.4; t < 31.0; t += beat) kick(t, 0.6);
for (let t = 25.4; t < 31.0; t += beat / 2) hat(t, 0.1, 0.25);
for (let t = 25.4 + beat; t < 31.0; t += beat * 2) snare(t, 0.28);
bass(25.4, 55, 1.8, 0.24); bass(27.2, 65.41, 1.8, 0.22); bass(29.0, 49, 1.8, 0.22);
const arp = [220, 277.18, 329.63, 440, 329.63, 277.18];
let ai = 0;
for (let t = 25.5; t < 30.9; t += 0.32) {
  pluck(t, arp[ai % arp.length], 0.1, (ai % 2) ? 0.3 : -0.3);
  ai++;
}
pad(25.4, 31.0, [110, 164.81, 220, 277.18], 0.15);
riser(30.4, 31.1, 0.4);
boom(31.2, 0.9);
// final
pad(31.2, 35.6, [110, 164.81, 220, 261.63], 0.2);
for (let t = 31.3; t < 35.1; t += beat * 2) hat(t, 0.05, 0.3, true);

// ---- master ----
let peak = 0;
for (let i = 0; i < N; i++) {
  const fade = i < SR * 0.4 ? i / (SR * 0.4) : 1;
  const tail = i > N - SR * 0.5 ? (N - i) / (SR * 0.5) : 1;
  L[i] = Math.tanh(L[i] * 1.35) * 0.85 * fade * tail;
  R[i] = Math.tanh(R[i] * 1.35) * 0.85 * fade * tail;
  peak = Math.max(peak, Math.abs(L[i]), Math.abs(R[i]));
}
const norm = 0.92 / (peak || 1);
const buf = Buffer.alloc(44 + N * 4);
buf.write('RIFF', 0); buf.writeUInt32LE(36 + N * 4, 4); buf.write('WAVE', 8);
buf.write('fmt ', 12); buf.writeUInt32LE(16, 16); buf.writeUInt16LE(1, 20); buf.writeUInt16LE(2, 22);
buf.writeUInt32LE(SR, 24); buf.writeUInt32LE(SR * 4, 28); buf.writeUInt16LE(4, 32); buf.writeUInt16LE(16, 34);
buf.write('data', 36); buf.writeUInt32LE(N * 4, 40);
for (let i = 0; i < N; i++) {
  buf.writeInt16LE(Math.max(-32767, Math.min(32767, Math.round(L[i] * norm * 32767))), 44 + i * 4);
  buf.writeInt16LE(Math.max(-32767, Math.min(32767, Math.round(R[i] * norm * 32767))), 46 + i * 4);
}
const outDir = path.join(path.dirname(fileURLToPath(import.meta.url)), 'out');
fs.mkdirSync(outDir, { recursive: true });
fs.writeFileSync(path.join(outDir, 'promo.wav'), buf);
console.log('wrote promo.wav', (buf.length / 1e6).toFixed(1), 'MB, peak', peak.toFixed(2));
