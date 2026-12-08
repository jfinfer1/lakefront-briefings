#!/usr/bin/env python3
"""STEO social card v2 (Jack approved 2026-12-08: "B + D, chart left, cards right").
1200x675: navy header (date left, title centered, logo right), quarterly Brent/WTI line chart
with the EIA forecast shaded, 2x2 cards (annual value, change vs last edition, last/cur/next bars),
navy footer "Source: EIA" / "lakefrontfutures.com/briefing". Renders chart.html + chart.png (2x).
Usage: python3 chart.py DATA_JSON RELEASE_DATE(YYYY-MM-DD) OUT_DIR
Needs data.json from data.py with "quarterly" (added 2026-12-08). Old layout: chart_v1.py."""
import base64, datetime, html, json, math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
NAVY, WTI_C, WTI_TXT, ACT_C, FC_C = "#262a68", "#d4860b", "#8a5600", "#c5cae0", "#8f96c4"
RED, GREEN, GREY = "#b3261e", "#1a6e42", "#5a5f8f"

CSS = """
*{margin:0;padding:0;box-sizing:border-box}
body{font-family:'Montserrat',Arial,sans-serif;color:#1b1e4f}
.wrap{width:1200px;height:675px;background:#f4f5fa;display:flex;flex-direction:column;overflow:hidden}
.hdr{height:84px;flex-shrink:0;background:#262a68;padding:0 40px;display:grid;grid-template-columns:minmax(0,1fr) auto minmax(0,1fr);align-items:center;column-gap:24px}
.hdr .date{font-size:19px;font-weight:600;color:rgba(255,255,255,.8)}
.hdr h1{font-size:38px;font-weight:800;color:#fff;letter-spacing:-.5px;text-align:center;white-space:nowrap}
.hdr .lg{display:flex;justify-content:flex-end}.hdr img{height:46px;width:207px}
.body{flex:1;min-height:0;padding:24px 40px 20px;display:flex;gap:24px}
.chart{width:600px;flex-shrink:0;background:#fff;border-radius:14px;padding:20px 22px;display:flex;flex-direction:column;gap:10px}
.ct{display:flex;justify-content:space-between;align-items:center}
.ct .t{font-size:17px;font-weight:700}
.leg{display:flex;gap:16px;font-size:14px;font-weight:600}
.leg div{display:flex;align-items:center;gap:8px}.leg span{width:22px;height:4px;border-radius:2px}
.grid{flex:1;min-width:0;display:grid;grid-template-columns:repeat(2,minmax(0,1fr));grid-template-rows:repeat(2,minmax(0,1fr));gap:16px}
.card{background:#fff;border-radius:14px;padding:18px 20px;display:flex;flex-direction:column;text-align:center}
.card .l{font-size:15px;font-weight:700}
.card .v{font-size:34px;font-weight:800;color:#262a68;line-height:1.1;margin-top:6px}
.card .c{font-size:13px;font-weight:700;margin-top:4px}
.bars{margin-top:auto;display:flex;justify-content:space-around;align-items:flex-end;height:92px;border-bottom:1.5px solid #9aa0bf}
.bar{display:flex;flex-direction:column;align-items:center;gap:3px}
.bar .bv{font-size:12px;font-weight:600;color:#5a5f8f}.bar .bv.cur{font-weight:800;color:#262a68}
.bar .b{width:34px;border-radius:5px 5px 0 0}
.yrs{display:flex;justify-content:space-around;font-size:12px;font-weight:700;color:#5a5f8f;margin-top:6px}
.yrs .cur{color:#262a68}
.ftr{height:31px;flex-shrink:0;background:#262a68;padding:0 16px 0 28px;display:flex;align-items:center;justify-content:space-between;font-size:16px;font-weight:700;color:#fff}
"""

def svg_chart(q, edition):
    """Quarterly Brent/WTI lines, 12 quarters from q['first_year'] Q1; shade from the edition's quarter on."""
    b, w, y0 = q["brent"], q["wti"], q["first_year"]
    if len(b) != 12 or len(w) != 12: sys.exit("quarterly series must have 12 values")
    W, H, x0, x1, top, bot = 556, 430, 50, 516, 14, 390
    allv = b + w
    step = 10 if max(allv) - min(allv) <= 80 else 20
    lo = math.floor((min(allv) - 2) / step) * step
    hi = math.ceil((max(allv) + 2) / step) * step
    qw = (x1 - x0) / 12
    X = lambda i: x0 + qw * (i + .5)
    Y = lambda v: bot - (v - lo) / (hi - lo) * (bot - top)
    ed = datetime.datetime.strptime(edition, "%B %Y")
    fi = (ed.year - y0) * 4 + (ed.month - 1) // 3  # first forecast quarter index
    out = [f'<svg viewBox="0 0 {W} {H}" width="{W}" height="{H}" xmlns="http://www.w3.org/2000/svg" style="display:block;font-family:Montserrat,Arial,sans-serif">']
    if 0 <= fi < 12:
        sx = x0 + qw * fi
        out.append(f'<rect x="{sx:.1f}" y="{top}" width="{x1 - sx:.1f}" height="{bot - top}" fill="#eef0f7"/>')
        out.append(f'<text x="{sx + 10:.1f}" y="{bot - 10}" font-size="12" font-weight="700" fill="{GREY}" letter-spacing="1">EIA FORECAST</text>')
    v = lo + step
    while v < hi + .001:
        yy = Y(v)
        if v < hi: out.append(f'<line x1="{x0}" y1="{yy:.1f}" x2="{x1}" y2="{yy:.1f}" stroke="#dfe2ec" stroke-width="1"/>')
        out.append(f'<text x="40" y="{yy + 4.5:.1f}" font-size="13" fill="{GREY}" text-anchor="end">${v:g}</text>')
        v += step
    out.append(f'<line x1="{x0}" y1="{bot}" x2="{x1}" y2="{bot}" stroke="#9aa0bf" stroke-width="1.5"/>')
    for k in range(3):
        out.append(f'<text x="{x0 + qw * (4 * k + 2):.1f}" y="{bot + 26}" font-size="14" font-weight="700" fill="#1b1e4f" text-anchor="middle">{y0 + k}</text>')
    pts = lambda s: " ".join(f"{X(i):.1f},{Y(v):.1f}" for i, v in enumerate(s))
    for s, col in ((w, WTI_C), (b, NAVY)):
        out.append(f'<polyline points="{pts(s)}" fill="none" stroke="{col}" stroke-width="3.5" stroke-linejoin="round" stroke-linecap="round"/>')
    # Brent high label
    hi_i = max(range(12), key=lambda i: b[i])
    out.append(f'<circle cx="{X(hi_i):.1f}" cy="{Y(b[hi_i]):.1f}" r="5" fill="{NAVY}"/>')
    out.append(f'<text x="{X(hi_i):.1f}" y="{Y(b[hi_i]) - 10:.1f}" font-size="13" font-weight="700" fill="{NAVY}" text-anchor="middle">${b[hi_i]:.2f}</text>')
    # end labels, kept at least 18px apart (Brent above, WTI below)
    yb, yw = Y(b[-1]), Y(w[-1])
    lb, lw = yb - 4, yw + 17
    if lw - lb < 18: lb, lw = (lb + lw) / 2 - 9, (lb + lw) / 2 + 9
    out.append(f'<circle cx="{X(11):.1f}" cy="{yb:.1f}" r="5" fill="{NAVY}"/><circle cx="{X(11):.1f}" cy="{yw:.1f}" r="5" fill="{WTI_C}"/>')
    out.append(f'<text x="{X(11) + 9:.1f}" y="{lb:.1f}" font-size="13" font-weight="700" fill="{NAVY}">${b[-1]:.2f}</text>')
    out.append(f'<text x="{X(11) + 9:.1f}" y="{lw:.1f}" font-size="13" font-weight="700" fill="{WTI_TXT}">${w[-1]:.2f}</text>')
    out.append("</svg>")
    return "\n".join(out)

def card(label, s, fm, prev_mon, neutral, y):
    d = round(s["cur"] - s["prev_cur"], 2)
    if abs(d) < 0.005: chg, col = f"unch. vs. {prev_mon}", GREY
    else:
        chg = f'{"▲" if d > 0 else "▼"} {fm(abs(d))} vs. {prev_mon}'
        col = GREY if neutral else (GREEN if d > 0 else RED)
    vals = [s["last"], s["cur"], s["next"]]; m = max(vals)
    bars = ""
    for v, cls, colr in zip(vals, ("", " cur", ""), (ACT_C, NAVY, FC_C)):
        bars += f'<div class="bar"><div class="bv{cls}">{fm(v)}</div><div class="b" style="height:{72 * v / m:.0f}px;background:{colr}"></div></div>'
    return (f'<div class="card"><div class="l">{html.escape(label)}</div><div class="v">{fm(s["cur"])}</div>'
            f'<div class="c" style="color:{col}">{chg}</div><div class="bars">{bars}</div>'
            f'<div class="yrs"><div>{y - 1}</div><div class="cur">{y}</div><div>{y + 1}</div></div></div>')

def build(d, rel):
    s, y = d["series"], d["year"]
    if "quarterly" not in d: sys.exit("data.json has no 'quarterly' (re-run tools/steo/data.py)")
    money = lambda v: f"${v:.2f}"; plain = lambda v: f"{v:.2f}"
    pm = datetime.datetime.strptime(d["prev_edition"], "%B %Y").strftime("%b") + "."
    cards = "".join([card("Brent crude, $/bbl", s["brent"], money, pm, False, y),
                     card("WTI crude, $/bbl", s["wti"], money, pm, False, y),
                     card("Henry Hub, $/MMBtu", s["hh"], money, pm, False, y),
                     card("U.S. crude, mb/d", s["crude"], plain, pm, True, y)])
    fonts = open(os.path.join(HERE, "fonts.css")).read()
    logo = base64.b64encode(open(os.path.join(HERE, "logo_white.png"), "rb").read()).decode()
    rd = datetime.date.fromisoformat(rel)
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="UTF-8"><title>Short Term Energy Outlook {rd.strftime('%B')} {rd.day}, {rd.year}</title>
<style>{fonts}{CSS}</style></head>
<body><div class="wrap">
<div class="hdr"><div class="date">{rd.strftime('%B')} {rd.day}, {rd.year}</div><h1>Short Term Energy Outlook</h1><div class="lg"><img alt="Lakefront Futures" src="data:image/png;base64,{logo}"></div></div>
<div class="body">
<div class="chart"><div class="ct"><div class="t">Quarterly spot price, $/bbl</div><div class="leg"><div><span style="background:{NAVY}"></span>Brent</div><div><span style="background:{WTI_C}"></span>WTI</div></div></div>
{svg_chart(d["quarterly"], d["edition"])}
</div>
<div class="grid">{cards}</div>
</div>
<div class="ftr"><div>Source: EIA</div><div>lakefrontfutures.com/briefing</div></div>
</div></body></html>"""

def main(dp, rel, out):
    d = json.load(open(dp))
    os.makedirs(out, exist_ok=True); hp = os.path.join(out, "chart.html")
    open(hp, "w").write(build(d, rel))
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch(); pg = b.new_page(viewport={"width": 1200, "height": 675}, device_scale_factor=2)
        pg.goto("file://" + os.path.abspath(hp)); pg.wait_for_timeout(600)
        # layout guard: nothing may overflow its card/frame
        bad = pg.evaluate("""() => [...document.querySelectorAll('.card,.chart,.hdr,.ftr,.wrap')]
            .filter(e => e.scrollWidth > e.clientWidth + 1 || e.scrollHeight > e.clientHeight + 1).map(e => e.className)""")
        if bad: sys.exit(f"LAYOUT OVERFLOW in {bad}")
        pg.screenshot(path=os.path.join(out, "chart.png"), clip={"x": 0, "y": 0, "width": 1200, "height": 675}); b.close()
    print("OK", os.path.join(out, "chart.png"))

if __name__ == "__main__":
    main(*sys.argv[1:4])
