"""Mid-day / alert prices from investing.com (fetched through Make, no computer needed). Jack 12/30/2026.
Replaces yahoo.py for live prices: from 12/30 Yahoo's CME/CBOT/NYMEX/COMEX quotes are CME's hourly snapshots (taken :05,
static until the next one) with no intraday bars. investing.com is live (~0-10 min) and gives today's open.
Crypto (BTC/ETH spot) still comes from Yahoo (not CME, still live). 1-Month column + extremes still use Yahoo DAILY history.

usage:
  python3 investing.py urls [YYYY-MM-DD]  -> prints URLs to fetch with Make fetch_url, one per line, as "<tag> <url>":
        list  = api.investing.com table (all markets, one call)
        crypto = small Yahoo spark for BTC-USD,ETH-USD
        <key> = investing.com contracts page, only for markets whose investing front month != our contract (e.g. cattle)
  python3 investing.py build OUT LIST_JSON -  [HIST_A HIST_B] [key=CONTRACTS_HTML ...]
        -> writes OUT (same data.json shape as yahoo.py build; bars = {} since no intraday bars)
If a market's month doesn't match and no contracts page was given, build stops and names the page to fetch.
"""
import json, re, sys, html, datetime as dt
sys.path.insert(0, __file__.rsplit("/", 1)[0])
from yahoo import contract, R, CRYPTO, month_ago, session_open, CT

# key -> (investing.com pair id, contracts-page slug)
ID = {
 "corn": (8918, "us-corn"), "beans": (8916, "us-soybeans"), "wheat": (8917, "us-wheat"), "meal": (8919, "us-soybean-meal"),
 "soyoil": (8915, "us-soybean-oil"), "rice": (13916, "rough-rice"), "lc": (8914, "live-cattle"), "fc": (961618, "feeder-cattle"),
 "hogs": (8913, "lean-hogs"), "crude": (8849, "crude-oil"), "ng": (8862, "natural-gas"), "rbob": (954867, "gasoline-rbob"),
 "ho": (8988, "heating-oil"), "gold": (8830, "gold"), "silver": (8836, "silver"), "copper": (8831, "copper"),
 "plat": (8910, "platinum"), "pall": (8883, "palladium"), "cocoa": (8894, "us-cocoa"), "coffee": (8832, "us-coffee-c"),
 "sugar": (8869, "us-sugar-no11"), "cotton": (8851, "us-cotton-no.2"), "oj": (8891, "orange-juice"),
 "dx": (8827, None), "eur": (1055979, None), "gbp": (1055975, None),
 "es": (8839, None), "ym": (8873, None), "nq": (8874, None), "btc": (1055949, None), "ethc": (1170018, None),
 "zb": (8907, None), "zn": (8880, None), "zf": (8905, None),
}
LIST = "https://api.investing.com/api/financialdata/table/list/"
CRYPTO_URL = "https://query1.finance.yahoo.com/v7/finance/spark?range=2d&interval=5m&symbols=" + ",".join(CRYPTO.values())  # unused since 12/30 (CRYPTO empty)
MONTH_RE = re.compile(r"^[A-Z][a-z]{2} \d\d$")

def urls(today):
    print("list", LIST + ",".join(str(v[0]) for v in ID.values()))
    if CRYPTO: print("crypto", CRYPTO_URL)

def contracts_url(k): return f"https://www.investing.com/commodities/{ID[k][1]}-contracts"

def parse_list(f):
    d = json.load(open(f)); cols = [c["Key"] for c in d["@columns"]]; out = {}
    for r in d["data"]:
        row = r["data"] if isinstance(r, dict) and "data" in r else r
        x = dict(zip(cols, row)); out[str(r.get("pair") or r.get("id"))] = x
    return d, out

def parse_contracts(f, mon):
    """row for month `mon` ("Feb 27") from an investing.com <slug>-contracts page: Month Last Chg Open High Low Vol Time"""
    s = open(f, encoding="utf-8", errors="ignore").read()
    for m in re.finditer(r'<tr[^>]*id="pair_\d+"[^>]*>(.*?)</tr>', s, re.S):
        cells = [html.unescape(re.sub(r"<[^>]+>", "", c)).replace("\xa0", " ").strip()
                 for c in re.findall(r"<td[^>]*>(.*?)</td>", m.group(1), re.S)]
        cells = [c for c in cells if c]
        if cells and cells[0] == mon:
            num = lambda v: float(v.replace(",", "").rstrip("s"))
            return {"Last": num(cells[1]), "Open": num(cells[3]), "Time": cells[7] if len(cells) > 7 else ""}
    return None

def build(out, listf, cryptof, ha=None, hb=None, *extra):
    pages = dict(e.split("=", 1) for e in extra)
    if ha and "=" in ha: pages.update([ha.split("=", 1)]); ha = None
    if hb and "=" in hb: pages.update([hb.split("=", 1)]); hb = None
    now = dt.datetime.now(CT); today = now.date()
    _, rows = parse_list(listf)
    data = {"fetched_at": now.isoformat(), "date": today.isoformat(), "source": "investing.com", "markets": {}, "bars": {}}
    m1 = month_ago([ha, hb], today) if ha else {}
    latest, need = 0, []
    for k, (pid, slug) in ID.items():
        sym, mon = contract(k, today); x = rows.get(str(pid))
        if x is None: data["markets"][k] = {"error": "not in investing list", "symbol": sym}; continue
        last, o = x.get("Last"), x.get("Open")
        if x.get("Month") != mon:  # investing.com front month differs from ours (roll timing): use its contracts page
            if k not in pages:
                need.append((k, x.get("Month"), mon)); continue
            c = parse_contracts(pages[k], mon)
            if not c: data["markets"][k] = {"error": f"{mon} not on contracts page", "symbol": sym}; continue
            last, o = c["Last"], c["Open"]
        else:
            latest = max(latest, int(x.get("Time") or 0))
        try: last, o = float(str(last).replace(",", "")), float(str(o).replace(",", ""))
        except (TypeError, ValueError): data["markets"][k] = {"error": "no price", "symbol": sym}; continue
        if not o: data["markets"][k] = {"error": "not trading", "symbol": sym}; continue
        data["markets"][k] = {"last": last, "open": o, "pct": (last / o - 1) * 100, "month": mon, "symbol": sym}
        if sym in m1: data["markets"][k]["m1"] = m1[sym]
    if need:
        for k, im, mon in need: print(f"FETCH {k} {contracts_url(k)}   (investing.com front = {im}, ours = {mon})")
        raise SystemExit("re-run build with key=<contracts html> for the markets above")
    # crypto from Yahoo spark (spot, still live)
    for r in (json.load(open(cryptof))["spark"]["result"] if CRYPTO and cryptof not in (None, "-") else []):
        k = next(k for k, v in CRYPTO.items() if v == r["symbol"])
        x = r["response"][0]; ts = x.get("timestamp") or []; cl = x.get("indicators", {}).get("quote", [{}])[0].get("close") or []
        o, _ = session_open(ts, cl, True, now); last = x["meta"].get("regularMarketPrice")
        if last is None or o is None: data["markets"][k] = {"error": "no data", "symbol": r["symbol"]}; continue
        data["markets"][k] = {"last": last, "open": o, "pct": (last / o - 1) * 100, "month": None, "symbol": r["symbol"]}
        if r["symbol"] in m1: data["markets"][k]["m1"] = m1[r["symbol"]]
    if latest: data["price_time_ct"] = dt.datetime.fromtimestamp(latest, CT).strftime("%-I:%M %p CT")
    json.dump(data, open(out, "w"))
    print("prices as of", data.get("price_time_ct"), "| missing:", [k for k, v in data["markets"].items() if "error" in v])

if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "urls": urls(dt.date.fromisoformat(a[1]) if len(a) > 1 else dt.datetime.now(CT).date())
    elif a[0] == "build": build(*a[1:])
