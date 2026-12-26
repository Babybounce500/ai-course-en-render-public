// Captures a frame range of the HTML slides (Chrome/CDP) and pipes it to ffmpeg (video only).
// node render.js plan.json <startFrame> <endFrame> <out.mp4> <workerIndex>
const { spawn } = require('child_process'), fs = require('fs'), path = require('path'), os = require('os');
const plan = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
const F0 = +process.argv[3], F1 = +process.argv[4], OUT = process.argv[5], K = +(process.argv[6] || 0);
const sl = ms => new Promise(r => setTimeout(r, ms));
const PORT = 9400 + K * 10 + Math.floor(Math.random() * 9);
const prof = fs.mkdtempSync(path.join(os.tmpdir(), 'chrome-prof-'));
const chrome = spawn(process.env.CHROME || 'google-chrome', ['--headless=new', '--no-sandbox', '--disable-gpu', '--disable-dev-shm-usage', '--hide-scrollbars', '--force-device-scale-factor=1', '--window-size=1920,1080', '--allow-file-access-from-files', '--remote-debugging-port=' + PORT, '--user-data-dir=' + prof, 'about:blank'], { stdio: 'ignore' });
(async () => {
  let l; for (let i = 0; i < 100; i++) { await sl(300); try { l = await (await fetch(`http://127.0.0.1:${PORT}/json`)).json(); break; } catch { } }
  const ws = new WebSocket(l.find(t => t.type === 'page').webSocketDebuggerUrl); await new Promise(r => ws.onopen = r);
  let n = 0; const w = {}; ws.onmessage = e => { const m = JSON.parse(e.data); if (m.id && w[m.id]) { w[m.id](m); delete w[m.id]; } };
  const c = (method, params = {}) => new Promise(r => { w[++n] = r; ws.send(JSON.stringify({ id: n, method, params })); });
  const ev = async x => { const r = await c('Runtime.evaluate', { expression: x, returnByValue: true, awaitPromise: true }); if (r.result.exceptionDetails) throw new Error(JSON.stringify(r.result.exceptionDetails).slice(0, 400)); return r.result.result.value; };
  await c('Page.enable'); await c('Runtime.enable');
  await c('Emulation.setDeviceMetricsOverride', { width: 1920, height: 1080, deviceScaleFactor: 1, mobile: false });
  await c('Page.navigate', { url: plan.html }); await sl(2500);
  for (let i = 0; i < 60 && !(await ev(`document.readyState === 'complete' && document.querySelectorAll('.folie').length >= ${plan.folien.length}`)); i++) await sl(500);   // slow page load
  await ev('document.fonts.ready.then(()=>1)'); await sl(2500);   // wait for fonts + slide auto-fit
  await ev(fs.readFileSync(path.join(__dirname, 'anim_page.js'), 'utf8'));
  await ev(`window.__prep(${JSON.stringify({ folien: plan.folien })})`);
  const ff = spawn('ffmpeg', ['-y', '-v', 'error', '-f', 'image2pipe', '-framerate', String(plan.fps), '-c:v', 'mjpeg', '-i', '-',
    '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '23', '-pix_fmt', 'yuv420p', '-r', String(plan.fps), '-threads', '2', '-an', OUT], { stdio: ['pipe', 'inherit', 'inherit'] });
  let prevSig = null, buf = null, shots = 0;
  const t0 = Date.now();
  for (let f = F0; f < F1; f++) {
    const t = f / plan.fps;
    let si = plan.folien.length - 1; for (let i = 0; i < plan.folien.length; i++) if (t < plan.folien[i].start + plan.folien[i].laenge) { si = i; break; }
    const tl = t - plan.folien[si].start;
    const sig = await ev(`window.__set(${si},${tl.toFixed(4)},${t.toFixed(4)},${plan.gesamt})`);
    if (sig !== prevSig || !buf) { const r = await c('Page.captureScreenshot', { format: 'jpeg', quality: 90 }); buf = Buffer.from(r.result.data, 'base64'); prevSig = sig; shots++; }
    if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once('drain', r));
    if ((f - F0) % 240 === 0) process.stdout.write(`worker ${K}: frame ${f - F0}/${F1 - F0}, captured ${shots}, ${((Date.now() - t0) / 1000).toFixed(0)} s\n`);
  }
  ff.stdin.end(); const code = await new Promise(r => ff.on('close', r));
  console.log(`worker ${K} done: ${F1 - F0} frames, ${shots} captured, ${((Date.now() - t0) / 1000).toFixed(0)} s`);
  ws.close(); chrome.kill(); try { fs.rmSync(prof, { recursive: true, force: true }); } catch { }
  process.exit(code === 0 ? 0 : 1);
})().catch(e => { console.error('ERROR', e.message); chrome.kill(); process.exit(1); });
