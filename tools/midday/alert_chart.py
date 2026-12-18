#!/usr/bin/env python3
"""alert_chart.py BARS_JSON OUT_PNG — branded intraday candle chart for a market alert.
BARS_JSON: {"name": "Jan Crude Oil", "prev": 81.91, "dec": 2, "bars": [[ms,o,h,l,c],...]} (investing.com chart API)."""
import json, sys, os, datetime
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.offsetbox import OffsetImage, AnnotationBbox
from zoneinfo import ZoneInfo
here = os.path.dirname(os.path.abspath(__file__))
d = json.load(open(sys.argv[1])); out = sys.argv[2]
tz0 = ZoneInfo("America/Chicago")
bars = d["bars"]
if d.get("session_start_ct"):  # e.g. "17:00" previous day for CME globex
    h0, m0 = map(int, d["session_start_ct"].split(":"))
    lastdt = datetime.datetime.fromtimestamp(bars[-1][0] / 1000, tz0)
    start = (lastdt - datetime.timedelta(days=1 if (lastdt.hour, lastdt.minute) < (h0, m0) else 0)).replace(hour=h0, minute=m0, second=0)
    bars = [b for b in bars if b[0] / 1000 >= start.timestamp()]
prev = d["prev"]; dec = d.get("dec", 2)
last = bars[-1][4]; chg = last - prev; pct = chg / prev * 100
up = chg >= 0; G, R, NAVY, GOLD = "#1f8a4c", "#c0392b", "#1f2a5e", "#e8a33d"
fig = plt.figure(figsize=(12, 6.75), dpi=200); fig.patch.set_facecolor("white")
hdr = fig.add_axes([0, 0.80, 1, 0.20]); hdr.set_facecolor(NAVY); hdr.axis("off"); hdr.set_xlim(0, 1); hdr.set_ylim(0, 1)
hdr.add_patch(plt.Rectangle((0, 0), 1, 1, color=NAVY))
img = plt.imread(os.path.join(here, "..", "steo", "logo_white.png"))
hdr.add_artist(AnnotationBbox(OffsetImage(img, zoom=0.24), (0.85, 0.5), frameon=False))
hdr.text(0.04, 0.64, d["name"].upper(), color="white", ha="left", va="center", fontsize=24, fontweight="bold")
col = G if up else R
t1 = hdr.text(0.04, 0.26, f"{last:,.{dec}f}", color="white", ha="left", va="center", fontsize=19, fontweight="bold")
hdr.text(0.04 + 0.012 * len(f"{last:,.{dec}f}") + 0.02, 0.26, (f" {d['pill']} " if d.get("pill") else f" {chg:+,.{dec}f} ({pct:+.2f}%) "), color="white", ha="left", va="center", fontsize=15, fontweight="bold",
         bbox=dict(boxstyle="round,pad=0.35", fc=(d.get("pill_color") or col), ec=(d.get("pill_color") or col)))
ax = fig.add_axes([0.06, 0.185, 0.86, 0.57])
tz = ZoneInfo("America/Chicago")
for i, (t, o, h, l, c) in enumerate(bars):
    cc = G if c >= o else R
    ax.plot([i, i], [l, h], color=cc, lw=1)
    ax.add_patch(plt.Rectangle((i - 0.32, min(o, c)), 0.64, max(abs(c - o), (h - l) * 0.02 + 1e-9), color=cc))
ax.axhline(prev, color="#8a90a0", lw=1, ls=(0, (4, 3)))
ax.text(0, prev, f" {d.get('ref_label', 'Prev close')} {prev:,.{dec}f} ", color="#4b5563", fontsize=10, va="center", ha="left", bbox=dict(boxstyle="round,pad=0.25", fc="white", ec="#c9ced8"), zorder=5)
ax.axhline(last, color=col, lw=1, ls=":")
ax.annotate(f"{last:,.{dec}f}", xy=(len(bars) - 0.5, last), xytext=(6, 0), textcoords="offset points", va="center",
            fontsize=11, color="white", fontweight="bold", bbox=dict(boxstyle="round,pad=0.3", fc=col, ec=col), annotation_clip=False)
if d.get("daily"):
    ticks = [i for i in range(1, len(bars)) if datetime.datetime.fromtimestamp(bars[i][0] / 1000, tz).month != datetime.datetime.fromtimestamp(bars[i-1][0] / 1000, tz).month]
    labels = [datetime.datetime.fromtimestamp(bars[i][0] / 1000, tz).strftime("%b") for i in ticks]
else:
    ticks = [i for i, b in enumerate(bars) if datetime.datetime.fromtimestamp(b[0] / 1000, tz).minute == 0 and datetime.datetime.fromtimestamp(b[0] / 1000, tz).hour % 2 == 0]
    labels = [datetime.datetime.fromtimestamp(bars[i][0] / 1000, tz).strftime("%-I %p") for i in ticks]
ax.set_xticks(ticks); ax.set_xticklabels(labels, fontsize=10, color="#555")
ax.yaxis.tick_right(); ax.tick_params(axis="y", labelsize=10, colors="#555")
for s in ["top", "left"]: ax.spines[s].set_visible(False)
for s in ["right", "bottom"]: ax.spines[s].set_color("#ccd")
ax.grid(axis="y", color="#eef0f4"); ax.set_xlim(-1, len(bars) + 1)
lo = min(min(b[3] for b in bars), prev); hi = max(max(b[2] for b in bars), prev); pad = (hi - lo) * 0.08
ax.set_ylim(lo - pad, hi + pad)
step = (bars[1][0] - bars[0][0]) // 60000 if len(bars) > 1 else 15
now = datetime.datetime.fromtimestamp((bars[-1][0] + step * 60000) / 1000, tz)
ft = fig.add_axes([0, 0, 1, 0.065]); ft.axis("off"); ft.set_xlim(0, 1); ft.set_ylim(0, 1)
ft.add_patch(plt.Rectangle((0, 0), 1, 1, color=NAVY))
ft.text(0.04, 0.5, d.get("footer_left") or f"{step}-minute bars · {now.strftime('%b %-d, %Y')} · as of {now.strftime('%-I:%M %p')} CT", color="white", fontsize=10.5, va="center")
ft.text(0.96, 0.5, "lakefrontfutures.com/briefing", color="white", fontsize=10.5, va="center", ha="right")
fig.text(0.5, 0.092, "Trading futures involves risk of loss and is not suitable for all investors.", ha="center", va="center", fontsize=12, color="#4b5563")
fig.savefig(out, dpi=200); print(out)
