"""Exchange Direct quote board (Jack's office PC, paper login) -> overrides open/last in a data.json. Jack 12/30/2026.
Opens there = CQG / Lakefront Trader's open (8:30 day-session open for markets with a day session), which is what Jack wants.
Get the text: Exchange Direct > Quote Board tab "Page 1" (our contracts) > Quote Board menu > Copy to Clipboard, then read clipboard.
usage: python3 exdirect.py CLIP_TXT DATA_JSON   (DATA_JSON from investing.py build; edited in place; prints what it overrode)
Price suffixes: " S" settled, " D" delayed (NYMEX/COMEX on this login). '^' = eighths for grains (443^6 = 443.75), 32nds for ZB/ZN/ZF.
"""
import json, sys, re
sys.path.insert(0, __file__.rsplit("/", 1)[0])
from yahoo import contract, R
import datetime as dt
THIRTYSECONDS = {"zb", "zn", "zf"}
ED_ROOT = {"RB": "RBO", "CC": "ECO"}  # Exchange Direct symbols: RBOB = RBO, ICE cocoa = ECO

def num(s, k):
    s = s.replace(" S", "").replace(" D", "").replace(",", "").strip()
    if not s: return None
    if "^" in s:
        neg = s.startswith("-"); a, b = s.lstrip("-").split("^")
        v = int(a) + float(b) / (32 if k in THIRTYSECONDS else 8)
        return -v if neg else v
    return float(s)

def parse(f):
    rows = {}; syms = None
    for line in open(f).read().replace("\r", "").split("\n"):
        c = line.split("\t")
        if len(c) > 1 and c[0] == "": syms = c[1:]; continue
        if syms and c[0] in "OHLTD" and c[0]:
            for s, v in zip(syms, c[1:]):
                if s: rows.setdefault(s, {})[c[0]] = v
    return rows

def main(clip, dataf):
    d = json.load(open(dataf)); today = dt.date.fromisoformat(d["date"]); rows = parse(clip); used = []
    for k in R:
        sym = contract(k, today)[0].split(".")[0]           # ZCH27
        root = sym[:-3]; ed = ED_ROOT.get(root, root) + sym[-3:]
        r = rows.get(ed)
        if not r or k not in d["markets"]: continue
        o, t = num(r.get("O", ""), k), num(r.get("T", ""), k)
        if o is None or t is None: continue
        m = d["markets"][k]; m.update(open=o, last=t, pct=(t / o - 1) * 100, src="exchange-direct"); m.pop("error", None)
        used.append(k)
    d["source"] = "exchange-direct + investing.com"
    json.dump(d, open(dataf, "w"))
    print("Exchange Direct:", len(used), "markets | investing.com:", [k for k in R if k not in used])

if __name__ == "__main__": main(*sys.argv[1:3])
