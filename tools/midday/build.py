#!/usr/bin/env python3
"""build.py DATA_JSON OUT_DIR [--note "one sentence read"] [--time "11:30 AM CT"]
Writes OUT_DIR/midday-<date>.png (1200x675 @2x) and OUT_DIR/midday-<date>.txt (social text).
Prints moves past the alert thresholds (for the alert feature)."""
import json, sys, os, html, argparse, datetime, subprocess
here = os.path.dirname(os.path.abspath(__file__))
ap = argparse.ArgumentParser(); ap.add_argument("data"); ap.add_argument("out")
ap.add_argument("--note", default=""); ap.add_argument("--time", default="")
a = ap.parse_args()
raw = json.load(open(a.data)); raw = json.loads(raw) if isinstance(raw, str) else raw
m = raw["markets"]; date = raw["date"]
ORDER = [("Grains", "🌽", ["corn", "beans", "wheat"]), ("Livestock", "🐄", ["lc", "fc", "hogs"]),
         ("Energy", "🛢️", ["crude", "ng"]), ("Indices", "📈", ["es", "nq"])]
DEC = {"corn": 2, "beans": 2, "wheat": 2, "lc": 3, "fc": 3, "hogs": 3, "crude": 2, "ng": 3, "es": 2, "nq": 2}
ALERT = {"corn": 3, "beans": 3, "wheat": 3, "lc": 2.5, "fc": 2.5, "hogs": 2.5, "crude": 4, "ng": 7, "es": 2, "nq": 2}
SHORT = {"es": "E-mini S&P", "nq": "E-mini Nasdaq"}
rows = {}
for k, v in m.items():
    if v.get("last") is None or v.get("pct") is None: continue
    last = float(v["last"]); pct = float(v["pct"]); chg = last - last / (1 + pct / 100)
    mon = (v.get("month") or "").split(" ")[0]
    d = DEC[k]; label = f"{mon} {SHORT.get(k, v['name'])}".strip()
    rows[k] = dict(label=label, last=f"{last:,.{d}f}", chg=f"{chg:+,.{d}f}", pct=f"{pct:+.2f}%", up=pct >= 0, pctv=pct)
missing = [k for _, _, ks in ORDER for k in ks if k not in rows]
dt = datetime.date.fromisoformat(date); dstr = dt.strftime("%a %-m/%-d")
tm = a.time or "11:30 AM CT"
# text
lines = [f"Lakefront Midday Update | {dstr}, {tm}", ""]
for g, emo, ks in ORDER:
    lines.append(f"{emo} {g}")
    for k in ks:
        if k in rows: r = rows[k]; lines.append(f"{r['label']} {r['last']} ({r['chg']}, {r['pct']})")
    lines.append("")
if a.note: lines += [a.note, ""]
lines.append("lakefrontfutures.com/briefing")
os.makedirs(a.out, exist_ok=True)
txt = os.path.join(a.out, f"midday-{date}.txt"); open(txt, "w").write("\n".join(lines).strip() + "\n")
# graphic
fonts = open(os.path.join(here, "..", "steo", "fonts.css")).read()
import base64
logo = base64.b64encode(open(os.path.join(here, "..", "steo", "logo_white.png"), "rb").read()).decode()
cards = ""
for g, emo, ks in ORDER:
    rr = ""
    for k in ks:
        if k not in rows: continue
        r = rows[k]; col = "#1f8a4c" if r["up"] else "#c0392b"; arr = "▲" if r["up"] else "▼"
        rr += (f'<div class="row"><div class="lbl">{html.escape(r["label"])}</div><div class="px">{r["last"]}</div>'
               f'<div class="ch" style="color:{col}">{arr} {r["chg"]} <span>({r["pct"]})</span></div></div>')
    cards += f'<div class="card"><div class="ct">{g}</div>{rr}</div>'
page = f"""<!doctype html><html><head><meta charset="utf-8"><style>{fonts}
*{{box-sizing:border-box}}body{{margin:0;width:1200px;height:675px;font-family:Montserrat,Arial,sans-serif;background:#f4f5f9;color:#1b1f2a}}
.hd{{height:118px;background:#1f2a5e;display:flex;align-items:center;justify-content:space-between;padding:0 44px}}
.hd img{{height:62px}}.tt{{text-align:right;color:#fff}}.tt b{{display:block;font-size:34px;letter-spacing:3px;font-weight:800}}.tt span{{font-size:17px;color:#e8a33d;font-weight:700;letter-spacing:1px}}
.grid{{display:grid;grid-template-columns:repeat(2,1fr);gap:22px;padding:26px 44px 0}}
.card{{background:#fff;border:1px solid #e3e5e9;border-radius:6px;padding:16px 22px 10px;height:222px}}
.ct{{font-size:15px;font-weight:800;letter-spacing:2px;color:#1f2a5e;text-transform:uppercase;border-bottom:2px solid #e8a33d;padding-bottom:8px;margin-bottom:6px}}
.row{{display:grid;grid-template-columns:1.25fr .8fr 1.25fr;align-items:center;padding:9px 0;border-bottom:1px solid #eef0f4;font-size:19px}}
.row:last-child{{border-bottom:0}}.lbl{{font-weight:600}}.px{{font-weight:800;text-align:right;padding-right:14px}}.ch{{font-weight:700;text-align:right}}.ch span{{font-weight:600;font-size:16px}}
.ft{{position:absolute;bottom:0;left:0;right:0;height:40px;background:#1f2a5e;color:#fff;display:flex;justify-content:space-between;align-items:center;padding:0 44px;font-size:13px}}
</style></head><body><div class="hd"><img src="data:image/png;base64,{logo}"><div class="tt"><b>MIDDAY UPDATE</b><span>{dt.strftime('%A, %B %-d, %Y').upper()} · {tm}</span></div></div>
<div class="grid">{cards}</div><div class="ft"><span>Futures prices as of {tm}</span><span>lakefrontfutures.com/briefing</span></div></body></html>"""
hp = os.path.join(a.out, f"midday-{date}.html"); open(hp, "w").write(page)
png = os.path.join(a.out, f"midday-{date}.png")
js = f"""const {{chromium}}=require('playwright');(async()=>{{const b=await chromium.launch();const p=await b.newPage({{viewport:{{width:1200,height:675}},deviceScaleFactor:2}});
await p.goto('file://{hp}');await p.waitForTimeout(400);await p.screenshot({{path:'{png}'}});await b.close();}})();"""
subprocess.run(["node", "-e", js], check=True)
print(txt); print(png)
if missing: print("MISSING:", ",".join(missing))
for k, r in rows.items():
    if abs(r["pctv"]) >= ALERT[k]: print(f"ALERT: {r['label']} {r['pct']}")
