"""Mid-day / alert prices from Yahoo (fetched through Make, no computer needed). Jack 12/17/2026.

usage:
  python3 yahoo.py urls [YYYY-MM-DD]            -> prints the 2 Yahoo spark URLs to fetch (Make fetch_url)
  python3 yahoo.py build SPARK_A SPARK_B OUT [HIST_A HIST_B]  (HIST = extremes.py urls, adds 1-month change)
      -> writes OUT (data.json for build.py: markets{k:{last,open,prev,pct,month}},
                                                   plus bars{k:[[t,o,h,l,c],...]} for alert_chart / make_alert)
  python3 yahoo.py bars DATA_JSON KEY OUT        -> writes the bars file make_alert.py expects

Contracts are explicit (e.g. ZCH27.CBT), picked by the roll rules below so the month label is known.
Change is vs TODAY'S OPEN = close of the first 5-min bar after the session's last trading gap of 55+ min (Globex reopen, or the
day-session open for markets with no overnight session); crypto uses the 5 PM CT bar.
Yahoo CME data runs ~10 min behind; the price time is printed and stored as data['price_time_ct'].
"""
import json, sys, datetime as dt
from zoneinfo import ZoneInfo
CT = ZoneInfo("America/Chicago")
MC = "FGHJKMNQUVXZ"; MN = ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"]
G1, G2 = "HKNUZ", "FHKNQUX"
# key: (root, yahoo exchange, listed months, roll month offset vs contract month, roll day)
R = {
 "corn": ("ZC","CBT","HKNUZ",-1,25), "beans": ("ZS","CBT","FHKNQUX",-1,25), "wheat": ("ZW","CBT","HKNUZ",-1,25),
 "meal": ("ZM","CBT","FHKNQUVZ",-1,25), "soyoil": ("ZL","CBT","FHKNQUVZ",-1,25), "rice": ("ZR","CBT","FHKNUX",-1,25),
 "lc": ("LE","CME","GJMQVZ",0,20), "fc": ("GF","CME","FHJKQUVX",0,20), "hogs": ("HE","CME","GJKMNQVZ",0,7),
 "crude": ("CL","NYM",MC,-1,15), "ng": ("NG","NYM",MC,-1,22), "rbob": ("RB","NYM",MC,-1,25), "ho": ("HO","NYM",MC,-1,25),
 "gold": ("GC","CMX","GJMQVZ",-1,25), "silver": ("SI","CMX","HKNUZ",-1,25), "copper": ("HG","CMX","HKNUZ",-1,25),
 "plat": ("PL","NYM","FJNV",-1,25), "pall": ("PA","NYM","HMUZ",-1,25),
 "cocoa": ("CC","NYB","HKNUZ",-1,15), "coffee": ("KC","NYB","HKNUZ",-1,15), "sugar": ("SB","NYB","HKNV",-1,15),
 "cotton": ("CT","NYB","HKNVZ",-1,15), "oj": ("OJ","NYB","FHKNUX",-1,15),
 "dx": ("DX","NYB","HMUZ",0,10), "eur": ("6E","CME","HMUZ",0,10), "gbp": ("6B","CME","HMUZ",0,10),
 "es": ("ES","CME","HMUZ",0,10), "ym": ("YM","CBT","HMUZ",0,10), "nq": ("NQ","CME","HMUZ",0,10),
 "btc": ("BTC","CME",MC,0,20), "ethc": ("ETH","CME",MC,0,20),  # CME futures, not spot (Jack 12/30)
 "zb": ("ZB","CBT","HMUZ",-1,25), "zn": ("ZN","CBT","HMUZ",-1,25), "zf": ("ZF","CBT","HMUZ",-1,25),
}
CRYPTO = {}  # was spot BTC-USD/ETH-USD until 12/30; now CME futures via R

def contract(key, today):
    root, ex, months, off, day = R[key]
    y, m = today.year, today.month
    for i in range(0, 24):
        cm = (m - 1 + i) % 12 + 1; cy = y + (m - 1 + i) // 12
        if MC[cm-1] not in months: continue
        rm = cm + off; ry = cy
        if rm < 1: rm += 12; ry -= 1
        if today < dt.date(ry, rm, day):
            return f"{root}{MC[cm-1]}{str(cy)[2:]}.{ex}", f"{MN[cm-1]} {str(cy)[2:]}"
    raise SystemExit(f"no contract for {key}")

def symbols(today):
    s = {k: contract(k, today) for k in R}
    for k, v in CRYPTO.items(): s[k] = (v, None)
    return s

def urls(today):
    syms = [v[0] for v in symbols(today).values()]
    half = (len(syms) + 1) // 2
    base = "https://query1.finance.yahoo.com/v7/finance/spark?range=2d&interval=5m&symbols="
    return [base + ",".join(syms[:half]), base + ",".join(syms[half:])]

def session_open(ts, opens, crypto, now):
    if crypto:
        start = dt.datetime.combine(now.astimezone(CT).date(), dt.time(0), CT) - dt.timedelta(hours=7)
        for t, o in zip(ts, opens):
            if t >= start.timestamp() and o is not None: return o, t
        return None, None
    i0 = 0
    for i in range(1, len(ts)):
        if ts[i] - ts[i-1] >= 55 * 60: i0 = i  # Globex 4-5 PM break is 60 min; grains 7:45-8:30 pause is 45
    for i in range(i0, len(ts)):
        if opens[i] is not None: return opens[i], ts[i]
    return None, None

def month_ago(hist_files, today):
    """close of the first trading day on/after 30 days ago (1-month change; Jack 12/22). hist = extremes.py urls (1y daily spark).
    Yahoo stamps daily futures bars at the session START (5 PM CT the evening before), so +12h gives the trading day."""
    res = []
    for f in hist_files: res += json.load(open(f))["spark"]["result"]
    tgt = today - dt.timedelta(days=30); out = {}
    for r in res:
        if not r.get("response"): continue
        x = r["response"][0]; ts = x.get("timestamp") or []; cl = (x.get("indicators", {}).get("quote", [{}])[0].get("close") or [])
        best = None
        for t, c in zip(ts, cl):  # first trading day ON OR AFTER 30 days ago (Jack 12/22: matches a 1-month chart's first bar)
            if c is not None and dt.datetime.fromtimestamp(t + 12 * 3600, CT).date() >= tgt: best = c; break
        if best is not None: out[r["symbol"]] = best
    return out

def build(fa, fb, out, ha=None, hb=None):
    res = []
    for f in (fa, fb): res += json.load(open(f))["spark"]["result"]
    by = {r["symbol"]: r for r in res}
    now = dt.datetime.now(CT); today = now.date()
    data = {"fetched_at": now.isoformat(), "date": today.isoformat(), "source": "yahoo", "markets": {}, "bars": {}}
    m1 = month_ago([ha, hb], today) if ha else {}
    latest = 0
    for k, (sym, mon) in symbols(today).items():
        r = by.get(sym)
        if not r or not r.get("response"): data["markets"][k] = {"error": "no data", "symbol": sym}; continue
        x = r["response"][0]; m = x["meta"]; q = x.get("indicators", {}).get("quote", [{}])[0]
        ts = x.get("timestamp") or []; cl = q.get("close") or []
        # spark gives 5-min closes only: today's open = close of the session's first 5-min bar
        o, ot = session_open(ts, cl, k in CRYPTO, now)
        last = m.get("regularMarketPrice")
        if last is None or o is None: data["markets"][k] = {"error": "no session data", "symbol": sym}; continue
        if k not in CRYPTO and m.get("regularMarketTime", 0) < ot:  # no trade yet this session
            data["markets"][k] = {"error": "not trading", "symbol": sym}; continue
        latest = max(latest, m.get("regularMarketTime", 0)) if k not in CRYPTO else latest
        data["markets"][k] = {"last": last, "open": o, "pct": (last / o - 1) * 100, "month": mon, "symbol": sym}
        if sym in m1: data["markets"][k]["m1"] = m1[sym]
        # 15-min candles built from the 5-min closes (open = prior close)
        pts = [(t, c) for t, c in zip(ts, cl) if t >= ot and c is not None]; bars, prev = [], o
        for i in range(0, len(pts), 3):
            grp = [c for _, c in pts[i:i+3]]
            bars.append([pts[i][0], prev, max([prev] + grp), min([prev] + grp), grp[-1]]); prev = grp[-1]
        data["bars"][k] = bars
    if latest: data["price_time_ct"] = dt.datetime.fromtimestamp(latest, CT).strftime("%-I:%M %p CT")
    json.dump(data, open(out, "w"))
    print("prices as of", data.get("price_time_ct"), "| missing:", [k for k, v in data["markets"].items() if "error" in v])

def bars(dataf, key, out):
    d = json.load(open(dataf)); json.dump(d["bars"][key], open(out, "w")); print(len(d["bars"][key]), "bars")

if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "urls":
        t = dt.date.fromisoformat(a[1]) if len(a) > 1 else dt.datetime.now(CT).date()
        for u in urls(t): print(u)
    elif a[0] == "build": build(*a[1:6])
    elif a[0] == "bars": bars(*a[1:4])
