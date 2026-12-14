"""Big-move alert chart + draft post text.
usage: python3 make_alert.py DATA_JSON KEY BARS_JSON OUT_PNG
DATA_JSON = fetch.js output (same as build.py), KEY = market key (crude, ng, ...), BARS_JSON = bars.js output.
Prints the draft post text on the last line."""
import json, subprocess, sys, os, re
data, key, barsf, out = sys.argv[1:5]
raw = json.load(open(data)); raw = json.loads(raw) if isinstance(raw, str) else raw
v = raw["markets"][key]
src = open(os.path.join(os.path.dirname(__file__), "build.py")).read()
spec = {k: n for k, n, _ in re.findall(r'"(\w+)": \("([^"]+)", ("?\w+"?|\d+), [\d.]+\)', src)}
name = spec[key]; dec = re.search(rf'"{key}": \("[^"]+", ("?\w+"?|\d+)', src).group(1).strip('"')
dec = {"c8": 2, "b32": 3}.get(dec, dec); dec = int(dec)
mon = (v.get("month") or "").split(" ")[0]
mon = mon if mon[:1].isalpha() and not mon.startswith("HTTP") else ""
bars = json.load(open(barsf)); bars = json.loads(bars) if isinstance(bars, str) else bars
last = float(v["last"]); prev = round(float(v["open"]), dec); pct = (last / prev - 1) * 100  # vs today's open
full = f"{mon} {name}".strip()
json.dump({"name": full, "prev": prev, "dec": dec, "bars": bars, "ref_label": "Open"}, open("/tmp/alert_in.json", "w"))
subprocess.run([sys.executable, os.path.join(os.path.dirname(__file__), "alert_chart.py"), "/tmp/alert_in.json", out], check=True)
EMO = {"corn": "🌽", "beans": "🌱", "wheat": "🌾", "meal": "🌱", "soyoil": "🌱", "rice": "🌾", "lc": "🐄", "fc": "🐄", "hogs": "🐖",
       "crude": "🛢️", "ng": "🔥", "rbob": "⛽", "ho": "🛢️", "eth": "🌽", "gold": "🥇", "silver": "🥈", "copper": "🔶", "plat": "⚪", "pall": "⚪",
       "cocoa": "🍫", "coffee": "☕", "sugar": "🍬", "cotton": "🧵", "oj": "🍊", "btc": "₿", "ethc": "💠"}
p = abs(pct); amt = f"{p:.1f}%"
print(f"{EMO.get(key, '📊')} {name} is {'up' if pct >= 0 else 'down'} {amt} since the open, with {full} trading near {last:,.{dec}f} after opening at {prev:,.{dec}f}.")
