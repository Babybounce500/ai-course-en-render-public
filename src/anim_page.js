// In die Folien-Seite eingespritzt. Alle Zustände werden aus der Zeit berechnet (deterministisch, kein CSS-Timing).
(function () {
  const V2 = !!window.__V2;   // neue Effekte nur mit Schalter (Standard bleibt wie bisher)
  const F = [...document.querySelectorAll('.folie')];
  document.documentElement.style.cssText = 'overflow:hidden;background:#101820';
  document.body.style.cssText = 'margin:0;overflow:hidden;width:1920px;height:1080px;position:relative;background:#101820';
  F.forEach(f => { f.style.position = 'absolute'; f.style.left = '0'; f.style.top = '0'; f.style.width = '1920px'; f.style.height = '1080px'; f.style.display = 'none'; f.style.pageBreakAfter = 'auto'; });
  const pb = document.createElement('div');
  pb.style.cssText = 'position:absolute;left:0;bottom:0;height:9px;width:0;background:linear-gradient(90deg,#6fd3ff,#9b8cff);z-index:99;box-shadow:0 0 14px #6fd3ff';
  pb.style.display = 'none'; document.body.appendChild(pb); // Fortschrittsbalken aus (Daniel: störend)
  const drift = document.createElement('div');
  drift.style.cssText = 'position:absolute;width:900px;height:900px;border-radius:50%;background:radial-gradient(circle,rgba(111,211,255,.10),transparent 65%);z-index:0;pointer-events:none';
  document.body.appendChild(drift);

  const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
  const sm = x => { x = clamp(x); return x * x * (3 - 2 * x); };
  const eo = x => 1 - Math.pow(1 - clamp(x), 3);
  const eio = x => { x = clamp(x); return x < .5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2; };
  const relPos = (n, root) => { let x = 0, y = 0; while (n && n !== root) { x += n.offsetLeft; y += n.offsetTop; n = n.offsetParent; } return [x, y]; };
  const eob = x => { x = clamp(x); const c1 = 1.4, c3 = c1 + 1; return 1 + c3 * Math.pow(x - 1, 3) + c1 * Math.pow(x - 1, 2); };
  const SEL = '.knoten,.stufe,.karte,.zelle,.box,.schritt,.tab tr:not(:first-child),.licht,.item,.statement,.quiz,.prompt,.code,.demobox';
  const STOP = new Set('einen einer eines einem dieser diese dieses sowie werden wurde wurden kannst kannst nicht auch noch sich doch aber oder dann wenn weil damit mehr schon ganz immer jeden jede jedes sondern dafür davon dabei bereits eigene eigenen eigener deine deinen deiner deinem deines seine seinen these this that those with from have they their there which where while what when your into than then them each every does about being other such only also more most very will would should could just over under between before after'.split(' '));
  const words = t => (t.toLowerCase().match(/[a-zäöüß0-9@]{5,}/g) || []).filter(w => !STOP.has(w));
  const S = [];   // pro Folie: { el, groups:[{el,cue,codes,...}], merke, base, conn, sentences }

  window.__prep = function (plan) {
    plan.folien.forEach((fp, idx) => {
      const el = F[fp.nr - 1];
      const all = [...el.querySelectorAll(SEL)];
      const top = all.filter(e => !all.some(o => o !== e && o.contains(e)));
      const sents = fp.saetze;
      const gw = top.map(g => words(g.textContent));
      const df = {}; gw.forEach(ws => new Set(ws).forEach(w => df[w] = (df[w] || 0) + 1));
      const end = fp.vor + fp.dauer;
      const first = Math.max(0.9, fp.vor + 0.2);
      const stem = w => w.slice(0, 5);
      const toks = (fp.woerter || []).flatMap(x => x[0].toLowerCase().split(/[^a-zäöüß0-9]+/).filter(w => w.length >= 3).map(w => ({ w, st: stem(w), s: x[1] })));
      const gst = top.map(g => new Set(words(g.textContent).map(stem)));
      const dfs = {}; gst.forEach(st => st.forEach(w => dfs[w] = (dfs[w] || 0) + 1));
      // Ueberschriften zaehlen staerker als Fliesstext (auch 4-Buchstaben-Woerter): Element erscheint, wenn es genannt wird
      const kopfW = g => { const k = g.querySelector('h3,td:first-child,.statement b'); return k ? (k.textContent.toLowerCase().match(/[a-zäöüß0-9]{4,}/g) || []).filter(w => !STOP.has(w)).map(stem) : []; };
      const kst = top.map(g => new Set(kopfW(g))), dk = {}; kst.forEach(k => k.forEach(w => dk[w] = (dk[w] || 0) + 1));
      // Gemeinsame Zuordnung: jede Fundstelle bekommt Punkte, dann werden die Elemente in Lesereihenfolge verteilt.
      // Frei (jedes fuer sich) nur, wenn der Ton klar anders sortiert ist und es keine Schritte oder Tabellenzeilen sind.
      const kand = gst.map((st, gi) => toks.map((_, p) => {
        const stark = w => (kst[gi].has(w) && dk[w] === 1) || (st.has(w) && dfs[w] === 1), p0 = toks[p].st;
        if (!stark(p0) && !st.has(p0)) return 0;
        let sc = stark(p0) ? 0 : -1; const seen = new Set();
        for (let q = p; q < Math.min(toks.length, p + 14); q++) { const w = toks[q].st; if (seen.has(w)) continue; const kop = kst[gi].has(w) && dk[w] === 1; if (!st.has(w) && !kop) continue; seen.add(w); sc += ((st.has(w) ? (dfs[w] === 1 ? 3 : 1) : 0) + (kop ? 3 : 0)) * (1 - 0.05 * (q - p)); }
        if (kst[gi].has(p0) && dk[p0] === 1) sc += 2;   // Beginn mit dem Ueberschriftwort
        return sc >= 2 ? sc * (1 - 0.2 * p / toks.length) : 0;   // bei Gleichstand eher frueh
      }));
      const frei = kand.map(k => { let m = 0, at = -1; k.forEach((s, p) => { if (s > m) { m = s; at = p; } }); return { m, at }; });
      let pos = frei.map(f => f.at);
      if (toks.length && top.length > 1) {
        const T = toks.length, best = [new Array(T + 1).fill(0)], wahl = [];   // best[i][p]: beste Summe fuer die ersten i Elemente mit Stellen < p
        kand.forEach((k, i) => { const z = [0], w = [-1]; for (let p = 1; p <= T; p++) { let v = z[p - 1], c = w[p - 1]; const mit = k[p - 1] ? best[i][p - 1] + k[p - 1] : -1; if (best[i][p] > v) { v = best[i][p]; c = -1; } if (mit > v) { v = mit; c = p - 1; } z.push(v); w.push(c); } z[0] = 0; best.push(z); wahl.push(w); });
        const geordnet = []; let p = T; for (let i = kand.length - 1; i >= 0; i--) { const c = wahl[i][p]; geordnet[i] = c; if (c >= 0) p = c; }
        const summe = frei.reduce((x, f) => x + f.m, 0), fest = top.some(g => g.matches('.schritt,.tab tr'));
        if (fest || best[kand.length][T] >= summe * 0.6) pos = geordnet.map((c, i) => c < 0 && !fest && frei[i].m >= 5 ? frei[i].at : c);
      }
      let cues = pos.map(p => p >= 0 ? toks[p].s - 0.15 : NaN);
      if (top.length === 1) cues = [first];   // einziges Element: Folie nie leer stehen lassen
      if (!toks.length) {   // Rückfall ohne Wortzeiten: Satzzeiten
        cues = gw.map(ws => { const dist = ws.filter(w => df[w] === 1); const use = dist.length ? dist : ws; for (const s of sents) { const sl = s.text.toLowerCase(); if (use.some(w => sl.includes(w))) return s.von - 0.3; } return NaN; });
      }
      const known = cues.filter(c => !isNaN(c));
      for (let i = 0; i < cues.length; i++) if (isNaN(cues[i])) { const prev = [...cues.slice(0, i)].filter(c => !isNaN(c)).pop(), next = cues.slice(i + 1).find(c => !isNaN(c)); cues[i] = prev === undefined ? first : next !== undefined && next > prev ? Math.min(prev + 1.5, (prev + next) / 2) : prev + 1.5; }
      cues = cues.map(c => Math.max(c, first));
      { const ri = top.map((g, i) => g.matches('.tab tr') ? i : -1).filter(i => i >= 0); const sc2 = ri.map(i => cues[i]).sort((x, y) => x - y); ri.forEach((i, k) => { cues[i] = sc2[k]; }); }   // Tabellenzeilen in Lesereihenfolge einblenden
      const order = cues.map((c, i) => i).sort((a, b) => cues[a] - cues[b]);
      for (let k = 1; k < order.length; k++) if (cues[order[k]] < cues[order[k - 1]] + 0.7) cues[order[k]] = cues[order[k - 1]] + 0.7;
      const groups = top.map((g, i) => {
        const codes = [...g.querySelectorAll('.code')]; if (g.classList.contains('code')) codes.push(g);
        const tn = [];
        codes.forEach(c => { const w = document.createTreeWalker(c, NodeFilter.SHOW_TEXT); let n; while ((n = w.nextNode())) tn.push({ n, full: n.nodeValue }); });
        const total = tn.reduce((a, x) => a + x.full.length, 0);
        return { el: g, cue: cues[i], tn, total, bars: [...g.querySelectorAll('.mini i')], pops: [...g.querySelectorAll('.zahlbadge,.n,.ikon')], hls: [...g.querySelectorAll('.hl')] };
      });
      groups.forEach((g, i) => { const later = groups.filter(o => o.cue > g.cue + 0.01).map(o => o.cue); g.next = later.length ? Math.min(...later) : end - 0.1; });
      const merke = el.querySelector('.merke');
      const wrapWords = root => { const out = []; if (!root) return out; const w = document.createTreeWalker(root, NodeFilter.SHOW_TEXT); const nodes = []; let n; while ((n = w.nextNode())) if (n.nodeValue.trim() && !(n.parentElement.closest('.code') || n.parentElement.closest('.kicker'))) nodes.push(n);
        nodes.forEach(nd => { const f = document.createDocumentFragment(); nd.nodeValue.split(/(\s+)/).forEach(p => { if (!p) return; if (/^\s+$/.test(p)) f.appendChild(document.createTextNode(p)); else { const sp = document.createElement('span'); sp.textContent = p; f.appendChild(sp); out.push(sp); } }); nd.parentNode.replaceChild(f, nd); }); return out; };
      if (V2) { groups.forEach(g => { g.words = g.el.classList.contains('statement') ? wrapWords(g.el) : []; }); }
      const merkeWords = V2 ? wrapWords(merke) : [];
      const conn = [...el.querySelectorAll('.pfeil,.vs')].map(c => {
        const nxt = top.findIndex(g => (g.compareDocumentPosition(c) & Node.DOCUMENT_POSITION_PRECEDING));
        return { el: c, g: nxt };
      });
      const inGroup = e => top.some(g => g.contains(e)) || (merke && merke.contains(e));
      const base = [...el.querySelectorAll('.kicker,h1,.bild,.unter,.zeile,.fluss,.tab tr:first-child,.logo,.nr')].filter(e => !inGroup(e) && !e.closest('.merke'));
      const cm = sents.length ? Math.max(sents[sents.length - 1].von - 0.2, (cues.length ? Math.max(...cues) : first) + 1.2) : end - 2;
      let demo = null;
      const fr = el.querySelector('iframe.demobox');
      if (fr && fr.contentWindow && fr.contentWindow.DEMO) {
        const DM = fr.contentWindow.DEMO, A = { end: end }, norm = x => x.toLowerCase().replace(/[^a-zäöüß0-9]/g, '');
        let from = 0;
        Object.keys(DM.anchors || {}).forEach(k => {
          const kws = DM.anchors[k].map(norm).filter(Boolean);
          const hit = toks.find(x => x.s >= from && kws.some(w => x.w.includes(w) || (w.length >= 5 && x.w.startsWith(w.slice(0, 5)))));
          if (hit) { A[k] = +hit.s.toFixed(2); from = hit.s + 0.3; }
        });
        demo = { win: fr.contentWindow, A };
      }
      S[idx] = { el, fp, groups, merke, merkeWords, conn, base, cm: Math.min(cm, end - 0.8), end, demo };
    });
    window.__demoA = S.map(s => s && s.demo ? s.demo.A : null);
    return S.map(s => s.groups.map(g => +g.cue.toFixed(2)));
  };

  function setSlide(s, t, vis) {
    const { el, groups, merke, conn, base, end } = s;
    let sig = '';
    // Intro der Grundelemente
    base.forEach((e, i) => {
      const p = eo((t - 0.05 - i * 0.08) / 0.6);
      const isBild = e.classList.contains('bild');
      e.style.opacity = p; e.style.transform = isBild ? `scale(${0.94 + 0.06 * p})` : `translateX(${(1 - p) * -26}px)`;
      sig += p.toFixed(2);
    });
    const recap = sm((t - (end - 0.1)) / 0.5);
    groups.forEach((g, i) => {
      const nextCue = g.next;
      const p = eo((t - g.cue) / 0.7);
      let act = sm((t - g.cue) / 0.45) * (1 - sm((t - nextCue) / 0.45));
      act = act + (1 - act) * recap;
      const dim = p > 0 ? 1 - 0.5 * (1 - act) : 1;
      g.el.style.opacity = (p * dim).toFixed(3);
      g.el.style.transform = `translateY(${((1 - p) * 38).toFixed(1)}px) scale(${(1 + 0.012 * act * (1 - recap)).toFixed(4)})`;
      g.el.style.filter = p < 1 ? `blur(${((1 - p) * 9).toFixed(1)}px)` : 'none';
      const glow = act * (1 - recap);
      g.el.style.boxShadow = glow > 0.02 ? `0 0 ${(30 * glow).toFixed(0)}px rgba(111,211,255,${(0.5 * glow).toFixed(3)})` : 'none';
      g.act = act * (1 - recap); g.p = p;
      sig += p.toFixed(3) + act.toFixed(3);
      if (V2 && g.words && g.words.length) { const dur = Math.min(5, Math.max(1.5, g.words.length / 3.2)); const q = clamp((t - g.cue - 0.2) / dur) * g.words.length; g.words.forEach((w, k) => { const r = clamp(q - k); const on = r > 0 && r < 1.2 ? 1 : 0; w.style.opacity = (0.55 + 0.45 * clamp(r * 2)).toFixed(2); w.style.color = on ? '#ffe08a' : ''; }); sig += 'w' + Math.floor(q * 2); }
      if (g.total) {
        const q = clamp((t - g.cue - 0.15) / Math.min(3.2, Math.max(1.2, g.total / 55)));
        let left = Math.floor(q * g.total);
        g.tn.forEach(x => { const k = Math.max(0, Math.min(x.full.length, left)); left -= x.full.length; x.n.nodeValue = x.full.slice(0, k); });
        sig += 'c' + Math.floor(q * g.total);
        const done = q >= 1 ? sm((t - g.cue - 3.2) / 0.5) : 0;
        g.hls.forEach(h => { const pu = 0.5 + 0.5 * Math.sin(t * 5); h.style.boxShadow = q >= 1 ? `0 0 ${(6 + 10 * (0.5 + 0.5 * Math.sin(Math.round(t * 2) / 2 * 5)) * act).toFixed(1)}px rgba(255,212,121,${(0.35 + 0.5 * act).toFixed(2)})` : 'none'; });
        if (g.hls.length) sig += 'h' + Math.round(t * 2) + act.toFixed(1);
      }
      g.bars.forEach((b, k) => { const bp = eo((t - g.cue - k * 0.12) / 0.7); b.style.transformOrigin = 'bottom'; b.style.transform = `scaleY(${bp.toFixed(3)})`; sig += bp.toFixed(2); });
      g.pops.forEach(b => { const bp = eob((t - g.cue - 0.1) / 0.55); b.style.transform = `scale(${(0.2 + 0.8 * bp).toFixed(3)})`; sig += bp.toFixed(2); });
    });
    conn.forEach(c => {
      const g = c.g >= 0 ? groups[c.g] : null;
      const p = g ? eo((t - g.cue + 0.35) / 0.5) : 1;
      c.el.style.opacity = p.toFixed(3); c.el.style.transformOrigin = 'left center'; c.el.style.transform = `scaleX(${(0.3 + 0.7 * p).toFixed(3)})`;
      sig += p.toFixed(2);
    });
    if (merke) {
      const p = eob((t - s.cm) / 0.65);
      merke.style.opacity = clamp(p).toFixed(3); merke.style.transform = `translateY(${((1 - clamp(p)) * 70).toFixed(1)}px)`;
      sig += p.toFixed(3);
    }
    if (V2) {
      const bs = el.querySelectorAll('.bild');
      bs.forEach((b, k) => { const im = b.querySelector('img'); if (!im) return; b.style.overflow = 'hidden'; const u = clamp(t / (end + 0.001)); const dx = (k % 2 ? -1 : 1) * (u - 0.5) * 36, dy = (u - 0.5) * -22; im.style.transformOrigin = '50% 50%'; im.style.transform = `scale(${(1.06 + 0.14 * u).toFixed(4)}) translate(${dx.toFixed(1)}px,${dy.toFixed(1)}px)`; sig += 'k' + Math.round(u * 400); });
      if (s.merkeWords && s.merkeWords.length) { const q = clamp((t - s.cm - 0.4) / Math.min(3, Math.max(1.2, s.merkeWords.length / 4))) * s.merkeWords.length; s.merkeWords.forEach((w, k) => { const r = clamp(q - k); w.style.color = (r > 0 && r < 1.2) ? '#ffe08a' : ''; }); sig += 'm' + Math.floor(q * 2); }
    }
    if (s.demo) { sig += 'D' + s.demo.win.DEMO.set(Math.max(0, t), s.demo.A); }
    const h1 = el.querySelector('h1');
    if (h1) { const g = 0.35 + 0.25 * Math.sin(Math.round(t * 1.5) / 1.5 * 2.2); h1.style.filter = `drop-shadow(0 0 ${(10 + 14 * g).toFixed(1)}px rgba(111,211,255,${(0.25 + 0.3 * g).toFixed(2)}))`; sig += 'g' + Math.round(t * 1.5); }
    return sig;
  }

  window.__set = function (si, t, gt, G) {
    let sig = '';
    S.forEach((s, i) => { if (s) s.el.style.display = (i === si || (i === si - 1 && t < 0.75)) ? 'block' : 'none'; });
    const cur = S[si], prev = S[si - 1];
    const e = eio(t / 0.7);
    const kind = (cur.fp.nr % 3);
    cur.el.style.transform = 'none'; cur.el.style.opacity = 1; cur.el.style.clipPath = 'none'; cur.el.style.zIndex = 2;
    if (prev) { prev.el.style.zIndex = 1; prev.el.style.transform = 'none'; prev.el.style.opacity = 1; prev.el.style.clipPath = 'none'; prev.el.style.filter = 'none'; }
    if (prev && t < 0.75) {
      if (kind === 0) { cur.el.style.transform = `translateX(${((1 - e) * 1920).toFixed(1)}px)`; prev.el.style.transform = `translateX(${(-e * 560).toFixed(1)}px)`; prev.el.style.opacity = (1 - e * 0.7).toFixed(3); }
      else if (kind === 1) { cur.el.style.opacity = e.toFixed(3); cur.el.style.transform = `scale(${(0.88 + 0.12 * e).toFixed(4)})`; prev.el.style.transform = `scale(${(1 + 0.18 * e).toFixed(4)})`; prev.el.style.opacity = (1 - e).toFixed(3); }
      else { cur.el.style.clipPath = `inset(0 ${((1 - e) * 100).toFixed(2)}% 0 0)`; }
      sig += 't' + e.toFixed(3);
    }
    sig += setSlide(cur, t, true);
    if (V2) {
      const end = cur.end, u = clamp(t / end);
      let cxs = 0, cys = 0, ws = 0, mx = 0;
      cur.groups.forEach(g => { if (g.cx === undefined) { const [x, y] = relPos(g.el, cur.el); g.cx = x + g.el.offsetWidth / 2; g.cy = y + g.el.offsetHeight / 2; } const a = g.act || 0; cxs += g.cx * a; cys += g.cy * a; ws += a; mx = Math.max(mx, a); });
      const cx = ws > 0.001 ? cxs / ws : 960, cy = ws > 0.001 ? cys / ws : 540;
      const zoom = 1 + 0.018 * u + 0.05 * mx;
      if (!(prev && t < 0.75)) {
        const ox = 960 + (cx - 960) * 0.55, oy = 540 + (cy - 540) * 0.55;
        cur.el.style.transformOrigin = `${ox.toFixed(0)}px ${oy.toFixed(0)}px`;
        cur.el.style.transform = `scale(${zoom.toFixed(4)})`;
      } else cur.el.style.transformOrigin = '50% 50%';
      sig += 'z' + zoom.toFixed(3) + Math.round(cx / 8) + Math.round(cy / 8);
    }
    if (prev && t < 0.75) sig += 'p';
    const pw = Math.round(gt / G * 1920 / 3) * 3; pb.style.width = pw + 'px'; sig += 'b' + pw;
    const a = Math.round(gt * 1.2) / 1.2 * 0.05;
    drift.style.left = (960 + Math.cos(a) * 700 - 450).toFixed(0) + 'px'; drift.style.top = (540 + Math.sin(a * 1.3) * 380 - 450).toFixed(0) + 'px'; sig += 'd' + Math.round(gt * 1.2);
    return sig;
  };
  return 'ok';
})();
