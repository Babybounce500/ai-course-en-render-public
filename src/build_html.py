# -*- coding: utf-8 -*-
"""Builds the slide deck HTML for one module from its deck JSON (no PDF step).
python src/build_html.py <module_dir> <out_dir>
module_dir: data/<N> (modul.json, bilder/, demos/); writes <out_dir>/Modul_<N>_en.html and links fonts/ + bilder/."""
import json, html, pathlib, re, shutil, sys
from theme_data import CSS, EXTRA, EXTRA2
E = html.escape
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
THEMES = {
    "blau": dict(A="#6fd3ff", B="#9b8cff", BG1="rgba(111,211,255,.22)", BG2="rgba(155,140,255,.22)", BG3="rgba(111,211,255,.08)"),
    "gruen": dict(A="#5ff0a8", B="#7fd8ff", BG1="rgba(95,240,168,.22)", BG2="rgba(127,216,255,.22)", BG3="rgba(95,240,168,.08)"),
    "orange": dict(A="#ffb454", B="#ff7a9c", BG1="rgba(255,180,84,.22)", BG2="rgba(255,122,156,.22)", BG3="rgba(255,180,84,.08)"),
    "violett": dict(A="#c08bff", B="#6fd3ff", BG1="rgba(192,139,255,.22)", BG2="rgba(111,211,255,.22)", BG3="rgba(192,139,255,.08)"),
    "rosa": dict(A="#ff7ac8", B="#ffc46b", BG1="rgba(255,122,200,.22)", BG2="rgba(255,196,107,.22)", BG3="rgba(255,122,200,.08)"),
    "gold": dict(A="#ffd35a", B="#ff9f6b", BG1="rgba(255,211,90,.22)", BG2="rgba(255,159,107,.22)", BG3="rgba(255,211,90,.08)"),
    "tuerkis": dict(A="#4fe3d0", B="#8fa8ff", BG1="rgba(79,227,208,.22)", BG2="rgba(143,168,255,.22)", BG3="rgba(79,227,208,.08)"),
    "rot": dict(A="#ff6b7a", B="#ffb86b", BG1="rgba(255,107,122,.22)", BG2="rgba(255,184,107,.22)", BG3="rgba(255,107,122,.08)"),
}


EXTRA3 = """
.inhalt{justify-content:flex-start;padding-top:1.55in;padding-bottom:.75in}
h1{font-size:.84in;line-height:1.08;margin-bottom:.12in}
.zelle p,.zelle li{font-size:.36in;line-height:1.4;overflow-wrap:anywhere}.zelle h3{overflow-wrap:break-word;hyphens:auto;-webkit-hyphens:auto}
.zelle ul{margin:.1in 0 0 .3in;color:#b8c8e0;font-size:.34in;line-height:1.5}
.zelle h3{font-size:.42in}
.tab td{font-size:.38in;padding:.24in .34in}.tab th{font-size:.28in}
.codebox{font-family:Consolas,'Courier New',monospace;background:#070d15;border:2px solid #24344c;border-radius:.18in;padding:.3in .4in;font-size:.32in;line-height:1.6;color:#cfe3ff;white-space:pre-wrap;word-break:normal;overflow-wrap:break-word}
.codebox .c{color:#6b7da0}.codebox .s{color:#9be28b}.codebox .k{color:#ff8fb0}
.schritt h3{font-size:.42in}.schritt p{font-size:.36in;line-height:1.4}
.statement{font-size:.58in}.codebox{font-size:.36in}.merke span{font-size:.36in}
"""



FIT = """<script>
addEventListener('load',()=>{document.fonts.ready.then(()=>{setTimeout(()=>{
 for(const i of document.querySelectorAll('.inhalt')){
  const w=i.firstElementChild; if(!w) continue;
  const cs=getComputedStyle(i), frei=i.clientHeight-parseFloat(cs.paddingTop)-parseFloat(cs.paddingBottom);
  let z=parseFloat(w.style.zoom)||1;
  for(; z>0.4 && w.getBoundingClientRect().height>frei; z-=0.02) w.style.zoom=z-0.02;
  if(z>=0.99){ for(; z<1.3 && w.getBoundingClientRect().height<frei*0.8; z+=0.02){ w.style.zoom=z+0.02; if(w.getBoundingClientRect().height>frei){w.style.zoom=z; break;} } }
 }
},50)});});
</script>"""



def neon(titel):
    w = titel.split()
    if len(w) <= 2:
        return f"<span class='neon'>{E(titel)}</span>"
    k = 2 if len(w) > 4 else 1
    return E(" ".join(w[:-k])) + " <span class='neon'>" + E(" ".join(w[-k:])) + "</span>"


def merke(t):
    return f'<div class="merke"><b>KEY TAKEAWAY</b><span>{E(t)}</span></div>' if t else ""


class G:
    neon = staticmethod(neon)

    @staticmethod
    def frame(k, titel, body, m):
        return f'<div class="inhalt"><div class="kicker">{E(k)}</div><h1>{neon(titel)}</h1>{body}{merke(m)}</div>'


def folie(nr, gesamt, inner):
    return ('<div class="folie"><div class="logo">AI-<span>COURSE</span></div>'
            f'<div class="nr">{nr:02d} / {gesamt}</div>\n {inner}\n<div class="streifen"></div></div>')


class Bilder:
    """Image assignment is fixed in data/<N>/bilder/zuordnung.json (key '<module>-<slide>-<slot>' -> image id)."""
    def __init__(self, d):
        p = d / "bilder" / "zuordnung.json"
        self.z = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
        self.files = json.loads((d / "bilder" / "dateien.json").read_text(encoding="utf-8")) if (d / "bilder" / "dateien.json").exists() else {}
        self.nr = self.fo = self.zahl = 0

    def setze(self, nr, fo):
        self.nr, self.fo, self.zahl = nr, fo, 0

    def waehle(self, text):
        key = f"{self.nr}-{self.fo}-{self.zahl}"; self.zahl += 1
        if key not in self.z:
            raise SystemExit(f"image assignment missing: {key}")
        return self.files[str(self.z[key])]


DEMODIR = None


def img2(f, w="100%", h="3in", extra=""):
    return f'<div class="bild" style="width:{w};height:{h};{extra}"><img src="bilder/pool2/{f}" alt=""></div>'


def liste(punkte):
    return "<ul>" + "".join(f"<li>{E(p)}</li>" for p in punkte) + "</ul>" if punkte else ""


def codehtml(code):
    out = []
    for z in code.split("\n"):
        z = E(z)
        z = re.sub(r"(&quot;.*?&quot;|&#x27;.*?&#x27;)", r"<span class='s'>\1</span>", z)
        z = re.sub(r"^(\s*)(#.*)$", r"\1<span class='c'>\2</span>", z)
        z = re.sub(r"^(\s*)(//.*)$", r"\1<span class='c'>\2</span>", z)
        out.append(z)
    return "\n".join(out)


def demo_html(name, static_t=22):
    t = (DEMODIR / f"{name}.html").read_text(encoding="utf-8")
    inj = f"<script>window.__STATIC_T={static_t};</script>"
    return t.replace("<head>", "<head>" + inj, 1) if "<head>" in t else inj + t


def render_demo(s):
    d = demo_html(s["demo"], s.get("static_t", 22))
    fr = (f'<iframe class="demobox" srcdoc="{html.escape(d, quote=True)}" scrolling="no" '
          f'style="width:1700px;height:640px;border:0;border-radius:18px;display:block;margin:.15in auto 0;'
          f'box-shadow:0 0 0 2px rgba(111,211,255,.35)"></iframe>')
    return G.frame(s["kicker"], s["titel"], fr, s.get("merke", ""))


def render(s, B):
    lay, it = s["layout"], s.get("items", [])
    if lay == "demo":
        return render_demo(s)
    text = s["titel"]
    bild = lambda w, h, ex="": img2(B.waehle(text), w, h, ex)
    mit = bool(s.get("bild"))
    if lay == "titel":
        pills = "".join(f'<div class="pill{" a" if i % 2 == 0 else ""}">{E(p)}</div>' for i, p in enumerate(s.get("pills", [])[:4]))
        return (f'<div class="inhalt" style="justify-content:center;padding-top:1.3in"><div style="display:grid;grid-template-columns:1.2fr .8fr;gap:.7in;align-items:center"><div>'
                f'<div class="kicker">{E(s["kicker"])}</div><h1 style="font-size:.95in">{G.neon(s["titel"])}</h1><p class="unter" style="font-size:.4in">{E(s["unter"])}</p><div class="zeile">{pills}</div></div>'
                f'{bild("100%", "6.4in")}</div></div>')
    if lay == "statement":
        e = it[0]; st = f'<div class="statement"><b>{E(e["kopf"])}</b> {E(e["text"])}</div>'
        body = (f'<div style="display:grid;grid-template-columns:1.5fr 1fr;gap:.45in;margin-top:.35in;align-items:center">{st}{bild("100%", "4in")}</div>' if mit
                else f'<div style="margin-top:.5in">{st}</div>')
    elif lay == "vergleich":
        a, b = it[:2]
        def seite(e, cls):
            return f'<div class="zelle {cls}"><h3>{E(e["kopf"])}</h3><p>{E(e["text"])}</p>{liste(e.get("punkte"))}</div>'
        body = f'<div style="display:grid;grid-template-columns:1fr .6in 1fr;gap:.2in;margin-top:.4in;align-items:stretch">{seite(a, "")}<div class="vs">VS</div>{seite(b, "b")}</div>'
    elif lay == "kacheln":
        n = len(it); cols = 2 if n in (2, 4) else 3
        cs = "".join(f'<div class="zelle {"b" if i % 2 else ""}"><div class="kopfzeile"><div class="zahlbadge">{i+1}</div><h3 style="margin:0">{E(e["kopf"])}</h3></div><p>{E(e["text"])}</p></div>' for i, e in enumerate(it))
        band = '<div style="height:.25in"></div>'
        body = f'{band}<div style="display:grid;grid-template-columns:repeat({cols},minmax(0,1fr));gap:.35in">{cs}</div>'
    elif lay == "bildkarten":
        cs = "".join(f'<div class="karte{" b" if i % 2 else ""}" style="padding:0;overflow:hidden">{img2(B.waehle(e["kopf"]), "100%", "2.2in", "border-radius:0;border:0")}<div style="padding:.26in .34in"><h3 style="margin:0 0 .1in;font-size:.36in">{E(e["kopf"])}</h3><p style="font-size:.3in">{E(e["text"])}</p></div></div>' for i, e in enumerate(it))
        body = f'<div class="karten" style="margin-top:.3in;grid-template-columns:repeat({min(len(it), 4)},1fr)">{cs}</div>'
    elif lay == "tabelle":
        sp = s.get("spalten", ["TOPIC", "MEANING"])
        rows = "".join(f'<tr><td>{E(e["kopf"])}</td><td>{E(e.get("text", ""))}</td></tr>' for e in it)
        body = f'<table class="tab" style="margin-top:.25in"><tr><th>{E(sp[0].upper())}</th><th>{E(sp[1].upper())}</th></tr>{rows}</table>'
    elif lay == "schritte":
        st = "".join(f'<div class="schritt"><div class="n">{i+1}</div><div><h3>{E(e["kopf"])}</h3><p>{E(e["text"])}</p></div></div>' for i, e in enumerate(it))
        body = (f'<div style="display:grid;grid-template-columns:1.5fr 1fr;gap:.5in;margin-top:.15in;align-items:center"><div>{st}</div>{bild("100%", "4.2in")}</div>' if mit
                else f'<div style="margin-top:.2in;max-width:16in">{st}</div>')
    elif lay == "split":
        li = "".join(f'<div class="zelle {"b" if i % 2 else ""}" style="margin-bottom:.2in"><h3>{E(e["kopf"])}</h3><p>{E(e["text"])}</p></div>' for i, e in enumerate(it))
        body = f'<div style="display:grid;grid-template-columns:.9fr 1.4fr;gap:.45in;margin-top:.2in;align-items:start">{bild("100%", "4.6in")}<div>{li}</div></div>'
    elif lay == "code":
        ex = "".join(f'<div class="zelle {"b" if i % 2 else ""}" style="margin-bottom:.2in"><h3>{E(e["kopf"])}</h3><p>{E(e["text"])}</p></div>' for i, e in enumerate(it))
        body = f'<div style="display:grid;grid-template-columns:1.25fr 1fr;gap:.45in;margin-top:.25in;align-items:start"><div class="codebox">{codehtml(s["code"])}</div><div>{ex}</div></div>'
    return G.frame(s["kicker"], s["titel"], body, s.get("merke", ""))



def baue(d, out):
    global DEMODIR
    d = pathlib.Path(d); out = pathlib.Path(out); out.mkdir(parents=True, exist_ok=True)
    DEMODIR = d / "demos"
    j = json.loads((d / "modul.json").read_text(encoding="utf-8"))
    nr = int(j["modul"]); sl = j["slides"]; Gn = len(sl); B = Bilder(d); teile = []
    for s in sl:
        B.setze(nr, s["n"]); teile.append(folie(s["n"], Gn, render(s, B)))
    HINT = '<div class="aihint" style="position:absolute;left:0;right:0;bottom:.32in;text-align:center;font-size:.2in;letter-spacing:.12em;color:#6b7da0;z-index:5">Narrated by an AI-generated voice</div>'
    teile[0] = teile[0].replace('<div class="streifen"></div>', HINT + '<div class="streifen"></div>', 1)
    TH = THEMES.get(j.get("theme", "blau"), THEMES["blau"])
    css = CSS.replace("</style>", EXTRA + EXTRA2 + EXTRA3 + "</style>", 1)
    for a, b in [("__BG1__", TH["BG1"]), ("__BG2__", TH["BG2"]), ("__BG3__", TH["BG3"]), ("__A__", TH["A"]), ("__B__", TH["B"])]:
        css = css.replace(a, b)
    t = out / "fonts"
    if t.exists(): shutil.rmtree(t)
    shutil.copytree(ROOT / "fonts", t)
    if (d / "bilder").exists():
        t = out / "bilder"
        if t.exists(): shutil.rmtree(t)
        shutil.copytree(d / "bilder", t)
    h = out / f"Modul_{nr}_en.html"
    h.write_text(css + "".join(teile) + FIT, encoding="utf-8")
    print(f"Modul {nr}: {Gn} slides -> {h}")
    return h


if __name__ == "__main__":
    baue(sys.argv[1], sys.argv[2])
