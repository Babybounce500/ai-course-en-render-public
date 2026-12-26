// Layoutpruefung ohne Modell: jedes Modul am Folienende aus dem Videozustand. Meldet Text ausserhalb des Bildes, abgeschnittenen Text, ueberlappende Bloecke, unsichtbare Elemente, zu kleine Schrift.
// node layout_test.js <module> <plan.json>   (informational; exit 0)
const { spawn } = require('child_process'), fs = require('fs'), path = require('path'), os = require('os');
const sl = ms => new Promise(r => setTimeout(r, ms)), PORT = 9850 + Math.floor(Math.random() * 100);
const chrome = spawn(process.env.CHROME || 'google-chrome', ['--headless=new', '--no-sandbox', '--hide-scrollbars', '--force-device-scale-factor=1', '--allow-file-access-from-files', '--window-size=1920,1080', `--remote-debugging-port=${PORT}`, `--user-data-dir=${path.join(os.tmpdir(), 'layout-' + Date.now())}`, 'about:blank'], { stdio: 'ignore' });
const pruef = i => { const el = document.querySelectorAll('.folie')[i], f = [], B = '.knoten,.stufe,.karte,.zelle,.box,.schritt,.tab tr,.statement,.prompt,.code,.demobox,.merke,h1,h2';
  const sicht = e => { let o = 1; for (let x = e; x && x !== document; x = x.parentElement) o *= +getComputedStyle(x).opacity; return o; }, kurz = e => e.textContent.trim().replace(/\s+/g, ' ').slice(0, 40);
  const w = document.createTreeWalker(el, NodeFilter.SHOW_TEXT); let kl = 99;
  while (w.nextNode()) { const n = w.currentNode; if (!n.textContent.trim()) continue; const p = n.parentElement, r = document.createRange(); r.selectNodeContents(n); const q = r.getBoundingClientRect(); if (!q.width) continue;
    if (q.left < 0 || q.top < 0 || q.right > 1921 || q.bottom > 1081) f.push('ausserhalb: ' + kurz(p));
    if (sicht(p) < 0.5 && !p.closest('.fuss,.nr')) f.push('unsichtbar: ' + kurz(p));
    for (let x = p; x && x !== el; x = x.parentElement) { const s = getComputedStyle(x); if (s.overflow !== 'visible' && s.display !== 'inline') { const c = x.getBoundingClientRect(); if (q.right > c.right + 2 || q.bottom > c.bottom + 2) f.push('abgeschnitten: ' + kurz(p)); } }
    if (n.textContent.trim().length > 25) kl = Math.min(kl, parseFloat(getComputedStyle(p).fontSize) * (q.height / Math.max(1, p.offsetHeight) > 0 ? 1 : 1)); }
  const b = [...el.querySelectorAll(B)].filter(e => e.offsetParent && e.textContent.trim()), R = b.map(e => e.getBoundingClientRect());
  for (let x = 0; x < b.length; x++) for (let y = x + 1; y < b.length; y++) { if (b[x].contains(b[y]) || b[y].contains(b[x])) continue; const u = Math.min(R[x].right, R[y].right) - Math.max(R[x].left, R[y].left), v = Math.min(R[x].bottom, R[y].bottom) - Math.max(R[x].top, R[y].top); if (u > 6 && v > 6) f.push('ueberlappt: ' + kurz(b[x]) + ' / ' + kurz(b[y])); }
  return { f: [...new Set(f)], kl }; };
(async () => {
  let l; for (let i = 0; i < 60; i++) { await sl(300); try { l = await (await fetch(`http://127.0.0.1:${PORT}/json`)).json(); break; } catch { } }
  const ws = new WebSocket(l.find(t => t.type === 'page').webSocketDebuggerUrl); await new Promise(r => ws.onopen = r);
  let n = 0; const w = {}; ws.onmessage = e => { const m = JSON.parse(e.data); if (w[m.id]) { w[m.id](m); delete w[m.id]; } };
  const c = (method, params = {}) => new Promise(r => { w[++n] = r; ws.send(JSON.stringify({ id: n, method, params })); });
  const ev = async x => { const r = await c('Runtime.evaluate', { expression: x, returnByValue: true, awaitPromise: true }); if (r.result.exceptionDetails) throw new Error(JSON.stringify(r.result.exceptionDetails).slice(0, 400)); return r.result.result.value; };
  await c('Page.enable'); await c('Emulation.setDeviceMetricsOverride', { width: 1920, height: 1080, deviceScaleFactor: 1, mobile: false });
  for (const nr of [process.argv[2]]) {
    const plan = JSON.parse(fs.readFileSync(process.argv[3], 'utf8')); await c('Page.navigate', { url: plan.html }); await sl(1500);
    for (let i = 0; i < 60 && !(await ev(`location.href.includes('Modul_${nr}_') && document.readyState === 'complete'`)); i++) await sl(500); await sl(4000);
    await ev(fs.readFileSync(path.join(__dirname, 'anim_page.js'), 'utf8')); await ev(`window.__prep(${JSON.stringify({ folien: plan.folien })})`);
    let bef = 0; const kl = [];
    for (let i = 0; i < plan.folien.length; i++) { const f = plan.folien[i], t = f.laenge - 0.6; await ev(`window.__set(${i},${t},${f.start + t},${plan.gesamt})`); const r = await ev(`(${pruef})(${i})`); kl.push(Math.round(r.kl)); if (r.f.length) { bef++; console.log(`Modul ${nr} Folie ${f.nr}: ${r.f.slice(0, 5).join(' | ')}`); } }
    console.log(`Modul ${nr}: ${plan.folien.length} Folien, ${bef} mit Befund, kleinste Schrift je Folie (px): ${kl.join(' ')}`);
  }
  ws.close(); chrome.kill(); process.exit(0);
})().catch(e => { console.error('FEHLER', e.message); chrome.kill(); process.exit(1); });
