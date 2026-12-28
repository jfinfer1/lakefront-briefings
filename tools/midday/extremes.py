"""5-month+ high/low alerts (Jack 12/18/2026). Runs in the 1:46 alert scan, after yahoo.py build.

  python3 extremes.py urls                                -> 2 Yahoo URLs (1 year of daily closes, same contracts as yahoo.py)
  python3 extremes.py scan HIST_A HIST_B DATA_JSON        -> prints EXTREME lines: key|low/high|months|last date at that level|caption
  python3 extremes.py chart V8_JSON DATA_JSON KEY KIND OUT_PNG
                                                          -> 6-month daily candle chart (V8_JSON = Yahoo v8 chart, range=6mo interval=1d,
                                                             URL from `extremes.py charturl KEY`)
Trigger: today's price is below every daily close of the last 5+ months (low) or above every one (high).
"months" = months since the contract last CLOSED at or beyond today's price; 24+ months -> "N-year"; beyond all history Yahoo has (10y max) -> "lowest/highest since <first bar>" (flag to verify). Jack 12/28: Feb nat gas was a 6-year low, not "1-year".
"""
import json, sys, os, subprocess, datetime as dt
from zoneinfo import ZoneInfo
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import yahoo
CT = ZoneInfo("America/Chicago")
MIN_MONTHS = 5
EMO = {"corn": "🌽", "beans": "🌱", "wheat": "🌾", "meal": "🌱", "soyoil": "🌱", "rice": "🌾", "lc": "🐄", "fc": "🐄", "hogs": "🐖",
       "crude": "🛢️", "ng": "🔥", "rbob": "⛽", "ho": "🛢️", "gold": "🥇", "silver": "🥈", "copper": "🔶", "plat": "⚪", "pall": "⚪",
       "cocoa": "🍫", "coffee": "☕", "sugar": "🍬", "cotton": "🧵", "oj": "🍊", "btc": "₿", "ethc": "💠"}
SHORT = {"crude": "crude", "ng": "nat gas", "rbob": "RBOB", "ho": "heating oil", "lc": "live cattle", "fc": "feeder cattle", "hogs": "lean hogs",
         "beans": "soybeans", "meal": "soybean meal", "soyoil": "soybean oil", "rice": "rough rice", "es": "S&P 500 futures", "ym": "Dow futures",
         "nq": "Nasdaq 100 futures", "dx": "the Dollar Index", "eur": "the Euro", "gbp": "the British Pound", "zb": "30-Yr T-Bonds",
         "zn": "10-Yr T-Notes", "zf": "5-Yr T-Notes", "btc": "Bitcoin", "ethc": "Ethereum", "sugar": "sugar", "oj": "orange juice"}

def urls(today=None):
    today = today or dt.datetime.now(CT).date()
    syms = [v[0] for v in yahoo.symbols(today).values()]; half = (len(syms) + 1) // 2
    base = "https://query1.finance.yahoo.com/v7/finance/spark?range=10y&interval=1d&symbols="
    return [base + ",".join(syms[:half]), base + ",".join(syms[half:])]

def charturl(key):
    sym = yahoo.symbols(dt.datetime.now(CT).date())[key][0]
    return f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}?range=6mo&interval=1d"

def months_between(a, b): return (b - a).days / 30.44

def scan(fa, fb, dataf):
    data = json.load(open(dataf)); today = dt.date.fromisoformat(data["date"])
    res = []
    for f in (fa, fb): res += json.load(open(f))["spark"]["result"]
    by = {r["symbol"]: r for r in res}
    out = []
    for k, (sym, mon) in yahoo.symbols(today).items():
        m = data["markets"].get(k, {}); last = m.get("last")
        r = by.get(sym)
        if last is None or not r or not r.get("response"): continue
        x = r["response"][0]; ts = x.get("timestamp") or []; cl = x["indicators"]["quote"][0].get("close") or []
        hist = [(dt.datetime.fromtimestamp(t + 12 * 3600, CT).date(), c) for t, c in zip(ts, cl) if c is not None]
        hist = [(d, c) for d, c in hist if d < today]
        if len(hist) < 100: continue                      # need ~5 months of closes
        for kind in ("low", "high"):
            hit = [d for d, c in hist if (c <= last if kind == "low" else c >= last)]
            if hit:
                mo = months_between(hit[-1], today)
                if mo < MIN_MONTHS: continue
                yrs = int(mo // 12)
                label, since = (f"{yrs}-year {kind}" if mo >= 24 else f"{int(mo)}-month {kind}"), hit[-1]
            else:   # beyond every close Yahoo has for this contract (up to 10y)
                if months_between(hist[0][0], today) < 11: continue
                label, since = f"lowest since {hist[0][0]:%b %Y}" if kind == "low" else f"highest since {hist[0][0]:%b %Y}", None
            name = SHORT.get(k, yahoo_name(k).lower())
            verb = "falls to" if kind == "low" else "climbs to"
            arrow = "📉" if kind == "low" else "📈"
            mshort = (mon or "").split(" ")[0]
            subj = f"{mshort} {name}".strip() if mshort and k not in ("btc", "ethc") else name[:1].upper() + name[1:]
            cap = (f"{EMO.get(k, '📊')}{arrow} {subj} {verb} a {label}" if since else
                   f"{EMO.get(k, '📊')}{arrow} {subj} {verb} its {label}")
            out.append((k, kind, label, since, cap))
            print(f"EXTREME: {k}|{kind}|{label}|{since or 'beyond history: contract first traded ' + str(hist[0][0]) + ', tell Jack'}|{cap}")
    if not out: print("no 5-month highs/lows")
    return out

def yahoo_name(k):
    src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "build.py")).read()
    import re; m = re.search(rf'"{k}": \("([^"]+)"', src); return m.group(1) if m else k

def chart(v8f, dataf, key, kind, out):
    data = json.load(open(dataf)); m = data["markets"][key]
    x = json.load(open(v8f))["chart"]["result"][0]; q = x["indicators"]["quote"][0]
    bars = [[t * 1000, o, h, l, c] for t, o, h, l, c in zip(x["timestamp"], q["open"], q["high"], q["low"], q["close"]) if None not in (o, h, l, c)]
    today = dt.date.fromisoformat(data["date"])
    if bars and dt.datetime.fromtimestamp(bars[-1][0] / 1000, CT).date() == today:
        bars[-1][4] = m["last"]; bars[-1][2] = max(bars[-1][2], m["last"]); bars[-1][3] = min(bars[-1][3], m["last"])
    else:
        bars.append([int(dt.datetime.now(CT).timestamp() * 1000), m["open"], max(m["open"], m["last"]), min(m["open"], m["last"]), m["last"]])
    src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "build.py")).read()
    import re; dec = re.search(rf'"{key}": \("[^"]+", ("?\w+"?|\d+)', src).group(1).strip('"'); dec = {"c8": 2, "b32": 3}.get(dec, dec); dec = int(dec)
    closes = [b[4] for b in bars[:-1]]
    ref = min(closes) if kind == "low" else max(closes)
    mon = (m.get("month") or "").split(" ")[0]
    name = f"{mon} {yahoo_name(key)}".strip() if key not in ("btc", "ethc") else yahoo_name(key)
    lab = "5-MONTH LOW" if kind == "low" else "5-MONTH HIGH"
    j = {"name": name, "prev": round(ref, dec), "dec": dec, "bars": bars, "daily": True,
         "ref_label": f"6-mo {'low' if kind == 'low' else 'high'} close", "pill": sys.argv[7] if len(sys.argv) > 7 else lab,
         "pill_color": "#c0392b" if kind == "low" else "#1f8a4c",
         "footer_left": f"Daily bars · 6 months · {dt.datetime.now(CT).strftime('%b %-d, %Y · as of %-I:%M %p')} CT"}
    json.dump(j, open("/tmp/extreme_in.json", "w"))
    subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "alert_chart.py"), "/tmp/extreme_in.json", out], check=True)
    print(out)

if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "urls": [print(u) for u in urls()]
    elif a[0] == "charturl": print(charturl(a[1]))
    elif a[0] == "scan": scan(*a[1:4])
    elif a[0] == "chart": chart(*a[1:6])
