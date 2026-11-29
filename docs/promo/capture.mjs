import fs from 'node:fs';
import path from 'node:path';

const PORT = Number(process.env.CDP_PORT || 9222);
const OUT = process.env.OUT_DIR || 'frames';
const FPS = Number(process.env.FPS || 30);
const DUR = Number(process.env.DUR || 30);
const URL_ = process.env.PAGE_URL || 'http://localhost:8123/?t=0';
const MODE = process.env.MODE || 'capture';

class CDP {
  constructor(url) { this.ws = new WebSocket(url); this.id = 0; this.pending = new Map(); this.events = new Map();
    this.ws.onmessage = (e) => { const m = JSON.parse(e.data);
      if (m.id && this.pending.has(m.id)) { const { res } = this.pending.get(m.id); this.pending.delete(m.id); res(m); }
      else if (m.method && this.events.has(m.method)) this.events.get(m.method).forEach((f) => f(m.params));
    };
  }
  open() { return new Promise((res, rej) => { this.ws.onopen = () => res(); this.ws.onerror = (e) => rej(e); }); }
  send(method, params = {}) { const id = ++this.id; return new Promise((res) => { this.pending.set(id, { res }); this.ws.send(JSON.stringify({ id, method, params })); }); }
  on(ev, fn) { if (!this.events.has(ev)) this.events.set(ev, []); this.events.get(ev).push(fn); }
}

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

async function pages() {
  const r = await fetch(`http://127.0.0.1:${PORT}/json/list`);
  return r.json();
}

const list = await pages();
const page = list.find((p) => p.type === 'page');
if (!page) throw new Error('no page target');
const cdp = new CDP(page.webSocketDebuggerUrl);
await cdp.open();
await cdp.send('Page.enable');
await cdp.send('Runtime.enable');
await cdp.send('Emulation.setDeviceMetricsOverride', { width: 1920, height: 1080, deviceScaleFactor: 1, mobile: false });

if (MODE === 'probe') {
  await cdp.send('Page.navigate', { url: URL_ });
  await sleep(4000);
  const r = await cdp.send('Runtime.evaluate', { expression: `(() => { const c=document.createElement('canvas'); const gl=c.getContext('webgl2'); const dbg=gl && gl.getExtension('WEBGL_debug_renderer_info'); return JSON.stringify({ ready: !!window.__ready, renderer: dbg ? gl.getParameter(dbg.UNMASKED_RENDERER_WEBGL) : 'none' }); })()`, returnByValue: true });
  console.log(r.result?.result?.value);
  process.exit(0);
}

fs.mkdirSync(OUT, { recursive: true });
await cdp.send('Page.navigate', { url: URL_ });
let ready = false;
for (let i = 0; i < 240 && !ready; i++) {
  await sleep(500);
  const r = await cdp.send('Runtime.evaluate', { expression: 'window.__ready === true', returnByValue: true });
  ready = r.result?.result?.value === true;
  if (i % 10 === 0) process.stdout.write(`\rwaiting ${i / 2}s`);
}
if (!ready) throw new Error('page not ready');
console.log('\nready, capturing');

const N = Math.round(FPS * DUR);
const t0 = Date.now();
for (let i = 0; i < N; i++) {
  const t = i / FPS;
  await cdp.send('Runtime.evaluate', { expression: `window.__renderAt(${t})`, returnByValue: true });
  const shot = await cdp.send('Page.captureScreenshot', { format: 'png', optimizeForSpeed: true });
  fs.writeFileSync(path.join(OUT, `f${String(i).padStart(4, '0')}.png`), Buffer.from(shot.result.data, 'base64'));
  if (i % 30 === 0) {
    const el = (Date.now() - t0) / 1000;
    process.stdout.write(`\rframe ${i}/${N}  ${el.toFixed(1)}s  ${(el / (i + 1) * 1000).toFixed(0)}ms/f`);
  }
}
console.log(`\ndone ${N} frames in ${((Date.now() - t0) / 1000).toFixed(1)}s`);
cdp.ws.close();
process.exit(0);
