#!/usr/bin/env python3
"""build.py DATA_JSON OUT_DIR [--note "one sentence read"] [--time "11:30 AM CT"]
Midday Update: OUT_DIR/midday-<date>.png (1080x1350 @2x, 4:5 for Instagram, fine on X/LinkedIn/FB)
and OUT_DIR/midday-<date>.txt (social text: core markets + biggest movers). Prints ALERT lines past thresholds."""
import json, os, html, argparse, datetime, subprocess, base64
here = os.path.dirname(os.path.abspath(__file__))
ap = argparse.ArgumentParser(); ap.add_argument("data"); ap.add_argument("out")
ap.add_argument("--note", default=""); ap.add_argument("--title", default="MID-DAY MARKET UPDATE"); ap.add_argument("--caption", default="Lakefront Mid-Day Market Update"); ap.add_argument("--cur", default="Current"); ap.add_argument("--time", default="11:30 AM CT")
a = ap.parse_args()
raw = json.load(open(a.data)); raw = json.loads(raw) if isinstance(raw, str) else raw
m = raw["markets"]; date = raw["date"]
# key: (label, decimals / 'c8' / 'b32', big-move alert % from today's open)
# Alert %s set 12/14 from 2 yrs of daily data: ~3rd-largest open-to-close move, so each market alerts ~1-2x a year.
SPEC = {"corn": ("Corn", "c8", 4), "beans": ("Soybeans", "c8", 3.5), "wheat": ("Wheat", "c8", 5), "meal": ("Soybean Meal", 1, 4),
        "soyoil": ("Soybean Oil", 2, 5.5), "oats": ("Oats", "c8", 6), "rice": ("Rough Rice", 3, 4.5),
        "lc": ("Live Cattle", 3, 3), "fc": ("Feeder Cattle", 3, 3.5), "hogs": ("Lean Hogs", 3, 4.5),
        "crude": ("Crude Oil", 2, 12), "ng": ("Natural Gas", 3, 12), "rbob": ("RBOB Gas", 4, 7), "ho": ("Heating Oil", 4, 11), "eth": ("Ethanol", 3, 6),
        "gold": ("Gold", 1, 5), "silver": ("Silver", 3, 10), "copper": ("Copper", 4, 6), "plat": ("Platinum", 1, 10), "pall": ("Palladium", 1, 10),
        "cocoa": ("Cocoa", 0, 10), "coffee": ("Coffee", 2, 8.5), "sugar": ("Sugar #11", 2, 5), "cotton": ("Cotton", 2, 4.5), "oj": ("Orange Juice", 2, 11),
        "es": ("S&P 500", 2, 4.5), "ym": ("Dow", 0, 3.5), "nq": ("Nasdaq 100", 2, 6),
        "dx": ("Dollar Index", 3, 1), "eur": ("Euro FX", 5, 1.5), "gbp": ("British Pound", 4, 1.2),
        "btc": ("Bitcoin", 0, 12), "ethc": ("Ether", 2, 15),
        "zb": ("30-Yr T-Bond", "b32", 2), "zn": ("10-Yr T-Note", "b32", 1), "zf": ("5-Yr T-Note", "b32", 0.8)}
COLS = [[("Grains", ["corn", "beans", "wheat", "meal", "soyoil", "rice"]), ("Livestock", ["lc", "fc", "hogs"]),
         ("Softs", ["cocoa", "coffee", "sugar", "cotton", "oj"]), ("Currencies", ["dx", "eur", "gbp"])],
        [("Energy", ["crude", "ng", "rbob", "ho", "eth"]), ("Metals", ["gold", "silver", "copper", "plat", "pall"]),
         ("Indices", ["es", "ym", "nq"]), ("Rates", ["zb", "zn", "zf"]), ("Crypto", ["btc", "ethc"])]]
TEXT = [("🌽 Grains", ["corn", "beans", "wheat"]), ("🐄 Livestock", ["lc", "fc", "hogs"]),
        ("🛢️ Energy", ["crude", "ng"]), ("📈 Indices", ["es", "nq"])]
def b32(x, sign=False):
    s = "-" if x < 0 else ("+" if sign else ""); x = abs(x); w = int(x); f = (x - w) * 32
    return f"{s}{w}-{f:04.1f}".replace(".0", "") if f % 1 else f"{s}{w}-{int(round(f)):02d}"
def c8(x, sign=False):
    s = "-" if x < 0 else ("+" if sign else ""); x = abs(x); w = int(x); e = round((x - w) * 8)
    if e == 8: w, e = w + 1, 0
    return f"{s}{w}'{e}"
# exchange tick sizes: snap quotes (the feed sometimes gives bid/ask midpoints) to a real tick
TICK = {"corn": .25, "beans": .25, "wheat": .25, "oats": .25, "meal": .1, "soyoil": .01, "rice": .005,
        "lc": .025, "fc": .025, "hogs": .025}
snap = lambda k, x: x if k not in TICK else round(round(x / TICK[k]) * TICK[k], 4)
rows = {}
for k, (name, dec, al) in SPEC.items():
    v = m.get(k, {})
    if v.get("last") in (None, "") or v.get("pct") is None: continue
    rawlast = float(v["last"]); last = snap(k, rawlast)
    if v.get("open") in (None, ""): continue
    op = snap(k, float(v["open"])); chg = last - op; pct = chg / op * 100 if op else 0  # change vs today's open (Jack 12/14)
    mon = (v.get("month") or "").split(" ")[0] if (v.get("month") or "")[:1].isalpha() and not (v.get("month") or "").startswith("HTTP") else ""
    if dec == "b32": ls, cs, os_ = b32(last), b32(chg, True), (b32(round(op * 64) / 64) if op is not None else "")
    elif dec == "c8": ls, cs, os_ = c8(last), c8(chg, True), (c8(op) if op is not None else "")
    else: ls, cs, os_ = f"{last:,.{dec}f}", f"{chg:+,.{dec}f}", (f"{op:,.{dec}f}" if op is not None else "")
    m1 = v.get("m1"); p1 = (last / snap(k, float(m1)) - 1) * 100 if m1 else None  # 1-month change (Jack 12/22)
    rows[k] = dict(p1=p1, label=f"{mon} {name}".strip(), short=name, last=ls, open=os_, chg=cs, pct=pct, up=pct >= 0, alert=abs(pct) >= al)
dt = datetime.date.fromisoformat(date); tm = a.time
# text
L = [f"Lakefront Midday Update | {dt.strftime('%a %-m/%-d')}, {tm}", ""]
for g, ks in TEXT:
    L.append(g)
    for k in ks:
        if k in rows: r = rows[k]; L.append(f"{r['label']} {r['last']} (UNCH)" if round(r['pct'], 2) == 0 else f"{r['label']} {r['last']} ({r['chg']}, {r['pct']:+.2f}%)")
    L.append("")
core = {k for _, ks in TEXT for k in ks}
movers = sorted([k for k in rows if k not in core], key=lambda k: -abs(rows[k]["pct"]))[:3]
if movers:
    L.append("⚡ Other big movers"); L += [f"{rows[k]['label']} {rows[k]['pct']:+.2f}%" for k in movers]; L.append("")
if a.note: L += [a.note, ""]
L.append("lakefrontfutures.com/briefing")
os.makedirs(a.out, exist_ok=True)
stem = os.path.join(a.out, f"{a.title.lower().replace(' ', '-')}-{date}")
# caption = the day's story (Jack 12/31): biggest moves vs each market's own alert threshold, not raw %, so a 3% Bitcoin day doesn't outrank a 4% corn day
def story():
    sc = sorted(rows, key=lambda k: -abs(rows[k]["pct"]) / SPEC[k][2])
    top = [k for k in sc if abs(rows[k]["pct"]) / SPEC[k][2] >= 0.2][:3]
    grains = [k for k in ("corn", "beans", "wheat") if k in rows]
    quiet_g = grains and all(abs(rows[k]["pct"]) < 0.5 for k in grains) and not set(top) & set(grains)
    if not top: return "Quiet morning across futures so far 📊"
    ph = [f'{rows[k]["short"]} {"up" if rows[k]["up"] else "down"} {abs(rows[k]["pct"]):.1f}%' for k in top]
    if quiet_g: ph.append("grains quiet")
    s = ", ".join(ph); s = s[0].upper() + s[1:]
    return s + (" 📈" if rows[top[0]]["up"] else " 📉")
cap = a.caption if a.caption != "Lakefront Mid-Day Market Update" else story() + "\n\nLakefront Mid-Day Market Update"
txt = stem + ".txt"; open(txt, "w").write(cap + "\n")
open(stem + "-full.txt", "w").write("\n".join(L).strip() + "\n")
# graphic
fonts = open(os.path.join(here, "..", "steo", "fonts.css")).read()
logo = base64.b64encode(open(os.path.join(here, "..", "steo", "logo_white.png"), "rb").read()).decode()
def m1_html(r):
    p = r["p1"]
    if p is None: return '<div class="m1">–</div>'
    if round(p, 1) == 0: return '<div class="m1" style="color:#6b7280">UNCH</div>'
    return f'<div class="m1" style="color:{"#1f8a4c" if p > 0 else "#c0392b"}">{p:+.1f}%</div>'
def col_html(groups):
    s = ""
    for g, ks in groups:
        rr = ""
        for k in ks:
            if k not in rows: continue
            r = rows[k]; c = "#1f8a4c" if r["up"] else "#c0392b"; ar = "▲" if r["up"] else "▼"
            chg_txt = "UNCH" if round(r["pct"], 2) == 0 else f'{ar} {r["pct"]:+.2f}%'
            if chg_txt == "UNCH": c = "#6b7280"
            rr += (f'<div class="row"><div class="lbl">{html.escape(r["label"])}</div><div class="op">{r["open"]}</div><div class="px">{r["last"]}</div>'
                   f'<div class="ch" style="color:{c}">{chg_txt}</div>{m1_html(r)}</div>')
        n = sum(1 for k in ks if k in rows)
        s += f'<div class="card" style="flex:{n + 1.3}"><div class="ct"><span>{g}</span><span class="h">Open</span><span class="h">{html.escape(a.cur)}</span><span class="h">Today</span><span class="h m1h">1 Month</span></div>{rr}</div>'
    return s
page = f"""<!doctype html><html><head><meta charset="utf-8"><style>{fonts}
*{{box-sizing:border-box}}body{{margin:0;width:1080px;height:1350px;font-family:Montserrat,Arial,sans-serif;background:#fff;color:#1b1f2a;position:relative}}
.hd{{height:140px;background:#1f2a5e;display:grid;grid-template-columns:1fr auto 1fr;align-items:center;padding:0 16px 0 36px;color:#fff}}
.dt{{display:flex;flex-direction:column;font-size:16px;line-height:1.35;color:#d6dbeb}}.dt b{{color:#fff;font-size:18px;letter-spacing:2px}}
.tt{{font-size:32px;letter-spacing:3px;font-weight:800;text-align:center;padding:0 16px;transform:translateX(-30px)}}.lg{{text-align:right}}.lg img{{height:58px}}
.cols{{display:grid;grid-template-columns:1fr 1fr;gap:14px;padding:14px 10px;position:relative;height:{1350-140-46-36}px}}.col{{display:flex;flex-direction:column;gap:12px}}
.card{{background:#fff;padding:8px 12px 4px;display:flex;flex-direction:column}}
.ct{{display:grid;grid-template-columns:minmax(0,1.8fr) minmax(0,.95fr) minmax(0,1fr) minmax(0,.95fr) minmax(0,.8fr);font-size:23px;font-weight:800;letter-spacing:1.5px;color:#1f2a5e;text-transform:uppercase;border-bottom:2px solid #1f2a5e;padding-bottom:6px;margin-bottom:2px}}.ct .h{{font-size:13px;letter-spacing:1px;color:#8a90a0;text-align:right;align-self:end}}
.row{{display:grid;grid-template-columns:minmax(0,1.8fr) minmax(0,.95fr) minmax(0,1fr) minmax(0,.95fr) minmax(0,.8fr);align-items:center;padding:4px 0;flex:1;font-size:18px;column-gap:6px}}.op{{text-align:right;color:#6b7280;font-weight:600}}
.row:last-child{{border-bottom:0}}.lbl{{font-weight:600;white-space:nowrap}}.px{{font-weight:800;text-align:right}}.ch{{font-weight:700;text-align:right;font-size:16px}}.m1{{font-weight:700;text-align:center;font-size:16px;border-left:2px solid #d5d9e4;align-self:stretch;display:flex;align-items:center;justify-content:center;margin-left:6px}}.ct .m1h{{text-align:center;white-space:nowrap;letter-spacing:.3px;border-left:2px solid #d5d9e4;margin-left:6px}}
.dc{{position:absolute;bottom:46px;left:0;right:0;height:36px;display:flex;align-items:center;justify-content:center;font-size:17px;font-weight:500;color:#4b5563}}
.ft{{position:absolute;bottom:0;left:0;right:0;height:46px;background:#1f2a5e;color:#fff;display:flex;justify-content:space-between;align-items:center;padding:0 40px;font-size:16px}}
</style></head><body><div class="hd"><div class="dt"><b>{dt.strftime('%A').upper()}</b><span>{dt.strftime('%B %-d, %Y')}</span><span>{tm}</span></div><div class="tt">{html.escape(a.title)}</div><div class="lg"><img src="data:image/png;base64,{logo}"></div></div>
<div class="cols"><div class="col">{col_html(COLS[0])}</div><div class="col">{col_html(COLS[1])}</div></div>
<div class="dc">Trading futures involves risk of loss and is not suitable for all investors.</div><div class="ft"><span>Prices as of {tm} · Today = vs. today's open · 1 Month = vs. 30 days ago</span><span>lakefrontfutures.com/briefing</span></div></body></html>"""
hp = stem + ".html"; open(hp, "w").write(page)
png = stem + ".png"
js = f"""const {{chromium}}=require('playwright');(async()=>{{const b=await chromium.launch();const p=await b.newPage({{viewport:{{width:1080,height:1350}},deviceScaleFactor:2}});
await p.goto('file://{hp}');await p.waitForTimeout(400);await p.screenshot({{path:'{png}'}});await b.close();}})();"""
subprocess.run(["node", "-e", js], check=True)
print(txt); print(png)
miss = [k for k in SPEC if k not in rows]
if miss: print("MISSING (no trade data today, left off):", ",".join(miss))
for k, r in rows.items():
    if r["alert"]: print(f"ALERT: {r['label']} {r['pct']:+.2f}% (threshold {SPEC[k][2]}%)")
