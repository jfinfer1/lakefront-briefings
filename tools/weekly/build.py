#!/usr/bin/env python3
"""Weekly "Reports Coming Out This Week" graphic + post (social only, no email).
Usage: python3 build.py CALENDAR_JSON MONDAY(YYYY-MM-DD) OUT_DIR -> chart.png, social.txt, week.json
CALENDAR_JSON from parse_calendar.py (Jack's trading calendar PDF).
Adds the weekly reports Lakefront posts that the calendar leaves out: Ethanol Report with EIA Energy
Stocks, on Friday Weekly Cattle/Hog Slaughter 1:00, and Commitment of Traders 2:30 on CFTC's release
dates (cot_schedule.json: holiday weeks move it, e.g. Thanksgiving -> Monday; years not listed = every Friday).
"""
import base64, datetime, html, json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
WEEKLY = {"Export Inspections", "Crop Progress", "API Energy Stocks", "EIA Energy Stocks", "Ethanol Report",
          "Jobless Claims", "Export Sales", "EIA Gas Storage", "Weekly Cattle Slaughter", "Weekly Hog Slaughter",
          "Commitment of Traders", "Dairy Products Sales"}
COVERED = ["Export Inspections", "Crop Progress", "EIA Energy Stocks", "Ethanol Report", "Dairy Products Sales",
           "Export Sales", "EIA Gas Storage", "Weekly Cattle Slaughter", "Weekly Hog Slaughter", "Commitment of Traders",
           "Cattle On Feed", "Livestock Slaughter", "USDA Supply/Demand", "WASDE", "Crop Production",
           "EIA Short Term Energy Outlook", "Fats & Oils", "Grain Crushings", "Cattle", "Hogs & Pigs", "Hogs and Pigs",
           "Grain Stocks", "Planted Acreage", "Prospective Plantings", "Winter Wheat Seedings", "Small Grains Summary",
           "US Trade Balance"]
# Regexes on the calendar's merged holiday line (it mixes US and foreign holidays, eves and observances).
US_HOLIDAYS = [(r"NEW YEAR[’']S DAY", "New Year's Day"), (r"MARTIN LUTHER KING", "MLK Day"), (r"PRESIDENTS", "Presidents Day"),
               (r"GOOD FRIDAY", "Good Friday"), (r"(?<!CONSTITUTION )MEMORIAL DAY", "Memorial Day"), (r"JUNETEENTH", "Juneteenth"),
               (r"INDEPENDENCE DAY", "Independence Day"), (r"(?<!/)LABOR DAY(?! \()", "Labor Day"), (r"COLUMBUS DAY", "Columbus Day"),
               (r"VETERANS DAY", "Veterans Day"), (r"(?<!LABOR )THANKSGIVING(?! \(CANADA\))(?! DAY OBSERVED \(JAPAN\))", "Thanksgiving"),
               (r"CHRISTMAS(?! EVE)", "Christmas")]
CLOSED = {"New Year's Day", "MLK Day", "Presidents Day", "Good Friday", "Memorial Day", "Juneteenth",
          "Independence Day", "Labor Day", "Thanksgiving", "Christmas"}
DAYN = ["Mon", "Tue", "Wed", "Thu", "Fri"]; DAYL = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]

def minutes(t):
    if not t: return 10**4
    h, m = map(int, t.split(":")); h = h + 12 if h < 7 else h   # 1:00-6:59 are afternoon
    return h * 60 + m

def us_holiday(hs):
    s = " ".join(hs).upper()
    for pat, v in US_HOLIDAYS:
        if re.search(pat, s): return v
    return None

def cot_day(d):
    sched = json.load(open(os.path.join(HERE, "cot_schedule.json")))
    yr = sched.get(str(d.year))
    return str(d) in yr if yr else d.weekday() in (2, 4)

def main(cp, monday, out):
    cal = json.load(open(cp)); mon = datetime.date.fromisoformat(monday)
    days = []
    for i in range(5):
        d = mon + datetime.timedelta(i); e = cal.get(str(d), {"holidays": [], "reports": []})
        if str(d) not in cal and (d.month, d.day) == (1, 1): e = {"holidays": ["NEW YEAR’S DAY"], "reports": []}  # next year's calendar not loaded yet
        hol = us_holiday(e.get("holidays", []))
        reps = [r for r in e["reports"] if r["time"] or r["name"] in ("EIA Short Term Energy Outlook",)]
        reps = [{"name": "Commitment of Traders" if r["name"].lower().startswith("commitment") else r["name"].rstrip("^* "), "time": r["time"]} for r in reps]
        if any(r["name"] == "EIA Energy Stocks" for r in reps) and not any(r["name"].startswith("Ethanol") for r in reps):
            t = next(r["time"] for r in reps if r["name"] == "EIA Energy Stocks"); reps.append({"name": "Ethanol Report", "time": t})
        if i == 4 and hol not in CLOSED:
            names = {r["name"] for r in reps}
            for n, t in [("Weekly Cattle Slaughter", "1:00"), ("Weekly Hog Slaughter", "1:00")]:
                if n not in names: reps.append({"name": n, "time": t})
        if cot_day(d) and hol not in CLOSED and not any(r["name"] == "Commitment of Traders" for r in reps):
            reps.append({"name": "Commitment of Traders", "time": "2:30"})
        reps.sort(key=lambda r: (minutes(r["time"]), r["name"]))
        days.append({"date": str(d), "holiday": hol, "reports": reps})
    counts = [len(x["reports"]) for x in days]; heavy = counts.index(max(counts)) if max(counts) >= 5 else None

    cards = []
    for i, x in enumerate(days):
        d = datetime.date.fromisoformat(x["date"]); body = []
        if x["holiday"]: body.append(f'<div class="holiday-note">🇺🇸 {html.escape(x["holiday"])}</div>')
        if x["holiday"] in CLOSED: body.append('<div class="closed-note">Markets closed</div>')
        for r in x["reports"]:
            cls = "report-item" if r["name"] in WEEKLY else "report-item monthly"
            body.append(f'<div class="{cls}"><span class="report-time">{r["time"] or ""}</span><span class="report-name">{html.escape(r["name"])}</span></div>')
        if not x["reports"]: body.append('<div class="no-reports">No reports scheduled</div>')
        if i == heavy: body.append('<div class="heavy-tag">📅 Heavy day</div>')
        cards.append(f'<div class="day-card"><div class="day-header"><span class="day-name">{DAYN[i]}</span>'
                     f'<span class="day-date">{d.day}</span></div><div class="day-body">{"".join(body)}</div></div>')
    t = open(os.path.join(HERE, "template_original.html"), encoding="utf-8").read()
    a = t.index('<div class="week-grid">') + len('<div class="week-grid">'); b = t.index('</div>\n  </div>\n  <div class="footer">')
    t = t[:a] + "\n" + "\n".join(cards) + "\n    " + t[b:]
    fri = mon + datetime.timedelta(4)
    rng = f"{mon.strftime('%B')} {mon.day}–{fri.day}, {fri.year}" if mon.month == fri.month else f"{mon.strftime('%B')} {mon.day} – {fri.strftime('%B')} {fri.day}, {fri.year}"
    t = re.sub(r'<span class="header-date">[^<]*</span>', f'<span class="header-date">{rng} CST</span>', t, count=1)
    fonts = "".join(f"@font-face{{font-family:'DM Sans';font-weight:{w};src:url(data:font/woff2;base64,"
                    f"{base64.b64encode(open(os.path.join(HERE, f'dm-sans-latin-{w}-normal.woff2'), 'rb').read()).decode()}) format('woff2')}}"
                    for w in (400, 500, 600, 700))
    t = re.sub(r'<link href="https://fonts.googleapis.com[^>]*>', "", t).replace("<style>", "<style>" + fonts, 1)
    t = t.replace("</style>", ".report-name{word-break:normal!important;overflow-wrap:normal!important;hyphens:none!important;min-width:0}"
                  ".report-item{min-width:0}"
                  ".closed-note{margin:0 12px 4px;padding:8px;font-size:14px;font-weight:700;color:#fff;background:var(--navy);border-radius:4px;text-align:center;letter-spacing:.5px;text-transform:uppercase}"
                  # Instagram rejects images wider than 1.91:1 (Jack, 11/18): force at least 16:9
                  ".container{min-height:619px;display:flex;flex-direction:column}.grid-wrapper{flex:1;display:flex;flex-direction:column}.week-grid{flex:1}</style>", 1)
    os.makedirs(out, exist_ok=True); hp = os.path.join(out, "chart.html"); open(hp, "w", encoding="utf-8").write(t)
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        br = p.chromium.launch(); pg = br.new_page(viewport={"width": 1120, "height": 800}, device_scale_factor=2)
        pg.goto("file://" + os.path.abspath(hp)); pg.wait_for_timeout(500)
        pg.locator(".container").screenshot(path=os.path.join(out, "chart.png")); br.close()

    # post text (Jack's 8/31 format)
    short = lambda d: f"{d.strftime('%b')} {d.day}"
    rng2 = f"{short(mon)}–{fri.day}" if mon.month == fri.month else f"{short(mon)}–{short(fri)}"
    hits = []
    for i, x in enumerate(days):
        ns = [r["name"] for r in x["reports"] if r["name"] not in WEEKLY and r["name"] in COVERED]
        if ns: hits.append((" and ".join(ns) if len(ns) < 3 else ", ".join(ns[:-1]) + " and " + ns[-1]) + " " + DAYL[i])
    closed = [f'{DAYL[i]} for {x["holiday"]}' for i, x in enumerate(days) if x["holiday"] in CLOSED]
    other = [f'{x["holiday"]} {DAYL[i]}' for i, x in enumerate(days) if x["holiday"] and x["holiday"] not in CLOSED]
    line = ", ".join(hits) + "." if hits else ""
    if closed: line = (line + " " if line else "") + "Markets closed " + ", ".join(closed) + "."
    if other: line = (line + " " if line else "") + ", ".join(other) + "."
    social = f"📊 Reports Coming Out This Week ({rng2})\n\n" + (line + "\n\n" if line else "") + "Stay informed by subscribing to lakefrontfutures.com/briefing/\n"
    open(os.path.join(out, "social.txt"), "w").write(social)
    json.dump(days, open(os.path.join(out, "week.json"), "w"), indent=1)
    print("OK"); print(social)

if __name__ == "__main__":
    main(*sys.argv[1:4])
