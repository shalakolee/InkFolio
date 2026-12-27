"""InkFolio Studio's self-contained, linked planner."""

from datetime import date, timedelta
from io import BytesIO
from calendar import Calendar
from math import cos, sin, pi
import re
import holidays
from paper import worksheet, COLORS, GUTTER, tint, date_fill
from reportlab import rl_config
from reportlab.pdfgen.canvas import Canvas
from reportlab.pdfbase.pdfmetrics import stringWidth
from notebooks import layouts, binder, organize, REFERENCES, pixels, stars

rl_config.useA85 = 0
DAY = timedelta(days=1)
GROUPS = {
    "Work": dict.fromkeys(
        [
            "Annual goals",
            "Quarterly goals",
            "Kanban",
            "Recurring tasks",
            "Priority matrix",
            "Focus sessions",
            "Clients",
            "Decisions",
            "Mind map",
            "Cornell notes",
            "Project plan",
            "Resources",
            "Project meetings",
            "Recurring",
            "Action index",
            "Master list",
            "Meeting notebook",
            "Weekly review",
            "Monthly review",
            "Quick capture",
            "Risk register",
        ]
    ),
    "Home": dict.fromkeys(
        [
            "Family calendar",
            "Chores",
            "Children",
            "Home care",
            "Vehicle care",
            "Trips",
            "Gifts",
            "Pets",
            "Recipes",
            "Want to try",
            "Conversions",
            "Recipe guide",
            "Meal ideas",
            "Kitchen stock",
            "Pet profile",
            "Pet sitter",
            "Meal prep",
            "Packing",
            "Grocery route",
        ]
    ),
    "Health": dict.fromkeys(
        [
            "Medication",
            "Sleep and mood",
            "Training",
            "Measurements",
            "Self care",
            "Habits",
            "Wheel of life",
            "Year in pixels",
            "Toolkit",
            "Reading",
        ]
    ),
    "Money": dict.fromkeys(
        ["Budget", "Recurring bills", "Bills", "Debt payoff", "Savings", "Transactions"]
    ),
    "Emergency": binder,
    "Productivity": organize,
    "Library": layouts,
}
ROUTES = {
    "Work": [
        "Annual goals|Quarterly goals|Monthly review|Weekly review",
        "Project plan|Project meetings|Resources|Risk register|Library/Timeline|Library/Delivery",
        "Clients|Project meetings|Decisions|Action index|Project plan",
        "Kanban|Master list|Priority matrix|Focus sessions|Recurring tasks",
        "Meeting notebook|Recurring|Action index|Cornell notes|Clients",
        "Mind map|Quick capture|Decisions|Project plan",
        "Weekly review|Kanban|Productivity/Inbox|Quick capture",
        "Master list|Productivity/Next actions|Action index|Project plan",
        "Risk register|Decisions|Quarterly goals",
    ],
    "Home": [
        "Family calendar|Children|Chores|Emergency/Children and dependents",
        "Home care|Vehicle care|Chores|Money/Bills|Emergency/Home and utilities",
        "Trips|Packing|Gifts|Money/Budget|Emergency/Vehicles",
        "Recipes|Kitchen stock|Want to try|Conversions|Recipe guide|Library/Kitchen notes",
        "Meal prep|Grocery route|Meal ideas|Kitchen stock|Recipes",
        "Pets|Pet profile|Pet sitter|Library/Health|Library/Weight|Library/Costs",
        "Family calendar|Meal prep|Trips|Pets",
    ],
    "Health": [
        "Self care|Wheel of life|Year in pixels|Toolkit|Sleep and mood",
        "Medication|Sleep and mood|Measurements|Emergency/Health card",
        "Training|Measurements|Habits|Sleep and mood",
        "Reading|Habits|Self care|Productivity/Reference",
    ],
    "Money": [
        "Budget|Bills|Debt payoff|Savings|Transactions",
        "Recurring bills|Bills|Budget|Transactions|Library/Expenses",
        "Savings|Debt payoff|Library/Review|Work/Annual goals",
    ],
    "Productivity": [
        "Inbox|Clarify|Next actions|Projects|Waiting for",
        "Someday|Reference|Weekly review|Inbox",
        "Projects|Next actions|Weekly review|Work/Project plan",
        "Clarify|Waiting for|Reference|Someday",
    ],
    "Emergency": [
        "Health card|Medications|Medical information|First aid kit|CPR basics",
        "Household members|Emergency contacts|Children and dependents|Pet care|Health card",
        "Meeting places|Evacuation plan|Emergency supplies|Home and utilities|Vehicles",
        "Legal documents|Final wishes|Insurance|Financial contacts|Health card",
        "First aid kit|Emergency supplies|Emergency contacts|Evacuation plan",
        "Pet care|Home/Pet sitter|Children and dependents",
    ],
    "Library": [
        "Brief|Timeline|Actions|Delivery|Resources|Work/Risk register",
        "Plan|Expenses|Review|Savings|Bills|Debt payoff",
        "Recipe|Kitchen notes|Want to try|Home/Conversions|Home/Meal ideas",
        "Profile|Health|Care|Weight|Costs|Pet sitter",
        "Check-in|Routine|Reflection|Toolkit|Health/Wheel of life",
        "Notes|Recurring|Action index|Work/Meeting notebook",
    ],
}


def related(groups, g, s, i):
    if g not in ROUTES:
        return [(g, t, i) for t in groups[g] if t != s][:4]
    dests = []
    for line in ROUTES[g]:
        items = line.split("|")
        if s not in items:
            continue
        for item in items:
            other, title = item.split("/", 1) if "/" in item else (g, item)
            dest = (other, title, i)
            if other in groups and dest != (g, s, i) and dest not in dests:
                assert title in groups[other], dest
                dests.append(dest)
    assert dests, (g, s)
    return dests[:5]


DAILY = ["Plan", "Tasks", "Journal", "Gratitude", "Meals"]
MODULES = DAILY + ["Meetings"] + list(GROUPS)
DEFAULTS = dict(
    start="2027-01-01",
    end="2027-12-31",
    week="Monday",
    owner="",
    brand="InkFolio",
    theme="Paper Pro Color",
    accent="",
    font="Serif",
    hand="Right",
    orientation="Portrait",
    spacing=32,
    meetings=5,
    opens=7,
    closes=20,
    holidays="",
    modules=MODULES,
    copies=4,
    clients=100,
    cover="Peaks",
    personal="",
    business="",
)
INK = "#142834"
PALE = "#E8EFED"
RULE = "#778695"
WHITE = "#FFFFFF"


def build(values, agenda=None):
    cfg = DEFAULTS | values
    agenda = agenda or {}
    begin, end = map(date.fromisoformat, (cfg["start"], cfg["end"]))
    if not 0 <= (end - begin).days <= 731:
        raise ValueError("Select an ordered range up to two years.")

    def number(key, low, high):
        n = int(cfg[key])
        if not low <= n <= high:
            raise ValueError(key + " out of range")
        return n

    spacing = number("spacing", 24, 48)
    opens = number("opens", 0, 23)
    closes = number("closes", opens + 1, 24)
    copies = number("copies", 1, 12)
    clients = number("clients", 12, 200)
    modules = cfg["modules"]
    kinds = [s for s in DAILY if s in modules]
    if "Meetings" in modules:
        kinds += ["Meet " + str(i + 1) for i in range(number("meetings", 1, 6))]
    if not kinds or "Plan" in kinds or "Meetings" in modules:
        kinds.append("Notes")
    groups = {k: v for k, v in GROUPS.items() if k in modules}
    for key in ["personal", "business"]:
        custom = {
            s.strip()[:40]: "Focus;Notes;Next steps"
            for s in cfg[key].splitlines()
            if s.strip()
        }
        if len(custom) > 12:
            raise ValueError("Choose up to 12 custom pages per category.")
        if custom:
            groups[key.title()] = custom
    theme = cfg["theme"]
    accent = (
        cfg["accent"]
        or {
            "Paper Pro Color": COLORS["Desk"],
            "Coastal": "#075952",
            "Minimal": "#222D31",
            "Colorful": "#303C86",
        }[theme]
    )
    if not re.fullmatch(r"#[0-9a-fA-F]{6}", accent):
        raise ValueError("Use a hex accent color")

    def contrast(color):
        return (
            INK
            if sum(
                int(color[i : i + 2], 16) * v
                for i, v in [(1, 0.3), (3, 0.59), (5, 0.11)]
            )
            > 150
            else WHITE
        )

    highlight = {
        "Paper Pro Color": "#A90036",
        "Minimal": INK,
        "Colorful": "#963750",
        "Coastal": "#974120",
    }[theme]
    heading = {
        "Serif": "Times-Roman",
        "Sans": "Helvetica-Bold",
        "Mono": "Courier-Bold",
    }[cfg["font"]]
    w, h = (864, 648) if cfg["orientation"] == "Landscape" else (648, 864)
    left = cfg["hand"] == "Left"
    color_mode = theme == "Paper Pro Color"
    base = accent
    x = GUTTER + (54 if left else 0)
    width = w - 2 * GUTTER - 54

    def shade(d):
        return date_fill(d, festival) if color_mode else None

    first = 6 if cfg["week"] == "Sunday" else 0
    cal = Calendar(first)
    days = [begin + i * DAY for i in range((end - begin).days + 1)]
    months = list(dict.fromkeys(d.replace(day=1) for d in days))

    def week(d):
        return d - (d.weekday() - first) % 7 * DAY

    weeks = list(dict.fromkeys(map(week, days)))
    festival = (
        holidays.country_holidays(
            cfg["holidays"], years=range(begin.year, end.year + 1)
        )
        if cfg["holidays"]
        else {}
    )
    buf = BytesIO()
    c = Canvas(buf, pagesize=(w, h), pageCompression=1, invariant=1)
    c.setTitle(cfg["brand"] + " | " + str(begin) + " - " + str(end))
    index = []

    def rect(a, b, u, v, color=None, edge=None):
        if edge:
            c.setStrokeColor(edge)
            c.setLineWidth(1.05)
        if color:
            c.setFillColor(color)
        c.rect(a, h - b - v, u, v, stroke=bool(edge), fill=bool(color))

    def line(a, b, r, s, color=RULE):
        c.setLineWidth(1.05)
        c.setStrokeColor(color)
        c.line(a, h - b, r, h - s)

    def label(
        a, b, s, size=12, color=INK, limit=width, font="Helvetica-Bold", center=False
    ):
        s = str(s).replace("\n", " ")
        size = max(9, min(size, limit * size / max(1, stringWidth(s, font, size))))
        if stringWidth(s, font, size) > limit + 0.01:
            while s and stringWidth(s + "...", font, size) > limit:
                s = s[:-1]
            s += "..."
        c.setFillColor(color)
        c.setFont(font, size)
        (c.drawCentredString if center else c.drawString)(a, h - b, s)

    def caption(a, baseline, text, size, color, limit, center=False):
        # Break at a word boundary before shrinking small tabs or reference text.
        text = str(text)

        def measure(t):
            return stringWidth(t, "Helvetica-Bold", 1)

        if " " in text and measure(text) * min(size, 11) > limit:
            choices = [
                (text[:i], text[i + 1 :]) for i, ch in enumerate(text) if ch == " "
            ]
            parts = min(choices, key=lambda pair: max(map(measure, pair)))
            for j, t in enumerate(parts):
                label(
                    a,
                    baseline - 7 + j * 13,
                    t,
                    min(size, 11),
                    color,
                    limit,
                    center=center,
                )
        else:
            label(a, baseline, text, size, color, limit, center=center)

    def hit(dest, a, b, u, v):
        if dest is not None:
            c.linkRect("", str(dest), (a, h - b - v, a + u, h - b), thickness=0)

    def button(a, b, u, v, title, dest, color=PALE):
        if color_mode and color == PALE:
            color = tint(accent, 21)
        rect(a, b, u - 2, v, color)
        caption(
            a + u / 2, b + v / 2 + 4, title, 13, contrast(color), u - 5, center=True
        )
        hit(dest, a, b, u - 2, v)

    def tabs(items, y, active=None):
        step = width / len(items)
        for i, (title, key) in enumerate(items):
            button(
                x + i * step, y, step, 35, title, key, accent if key == active else PALE
            )

    def page(key, title, section="Desk", prev=None, nxt=None, sub=""):
        nonlocal accent
        if color_mode:
            accent = base if section == "Desk" else COLORS[section]
        if index:
            c.showPage()
        index.append(key)
        c.bookmarkPage(str(key))
        if key == "cover":
            return
        if key in ["desk", "calendar"] + list(groups):
            c.addOutlineEntry(title, str(key))
        crumb = cfg["brand"].upper() + "    /    " + section.upper()
        daily = isinstance(key, tuple) and isinstance(key[0], date) and key[1] in kinds
        if daily and sub:
            crumb = sub
            sub = ""
        if color_mode:
            tone = COLORS["Emergency"] if daily and key[0] in festival else accent
            rect(x, 12, width - 202, 36, tone)
            label(x + 9, 35, crumb, 12, contrast(tone), width - 220)
        else:
            label(x, 36, crumb, 12, highlight, width - 210)
        hit("desk", x, 9, width - 215, 37)
        if prev:
            button(x + width - 198, 12, 46, 36, "<", prev)
        if nxt:
            button(x + width - 150, 12, 46, 36, ">", nxt)
        button(x + width - 102, 12, 104, 36, "Dashboard", "desk", accent)
        label(
            x,
            87,
            title,
            36,
            INK,
            (
                width - 116
                if isinstance(key, tuple)
                and isinstance(key[0], date)
                and agenda.get(str(key[0]))
                else width - 4
            ),
            heading,
        )
        if color_mode:
            rect(x, 100, width, 4, accent)
        else:
            line(x, 101, x + width, 101, INK)
        rail = [("Desk", "desk"), ("Dates", "calendar")] + [(k, k) for k in groups]
        d = min(90, (h - 52) / len(rail))
        for i, (name, target) in enumerate(rail):
            color = (
                accent
                if theme != "Colorful"
                else [accent, "#8C3F24", "#006158", "#71395B"][i % 4]
            )
            if color_mode:
                color = base if name == "Desk" else COLORS[name]
            a = GUTTER if left else w - GUTTER - 43
            b = 24 + i * d
            background = (
                color if name == section else (tint(color, 39) if color_mode else PALE)
            )
            rect(a, b, 43, d - 3, background)
            if color_mode:
                rect(a if left else a + 36, b, 7, d - 3, color)
                if name == section:
                    rect(a + 4 if left else a + 30, b + 5, 8, 4, contrast(color))
            c.saveState()
            c.translate(a + (24 if left else 19), h - b - d / 2)
            c.rotate(90)
            c.setFillColor(contrast(color) if name == section else INK)
            c.setFont(
                "Helvetica-Bold",
                min(12, (d - 7) / stringWidth(name, "Helvetica-Bold", 1)),
            )
            c.drawCentredString(0, -4, name)
            c.restoreState()
            hit(target, a, b, 43, d - 3)
        label(x, h - 18, sub, 11, highlight, width - 62)
        label(x + width - 40, h - 18, str(len(index)), 11)

    def sheet(name, top=163, bottom=None):
        worksheet(
            c, name, x, top, width, bottom or h - 52, accent, spacing, first, color_mode
        )

    def table(spec, top=163, a=x, u=width, bottom=h - 43):
        if isinstance(spec, str):
            spec = [(s, 1) for s in spec.split(";")]
        weights = sum(v for s, v in spec)
        free = bottom - top - 36 * len(spec)
        for title, weight in spec:
            size = 26 + weight * free / weights
            labels = title.lstrip("+").split("|")
            col = u / len(labels)
            rect(
                a,
                top,
                u,
                26,
                (
                    tint(COLORS["Health"] if title == "+Top three" else accent, 27)
                    if color_mode
                    else PALE
                ),
            )
            for j, s in enumerate(labels):
                label(a + col * j + 5, top + 18, s.strip().upper(), 11, INK, col - 8)
                if j:
                    line(a + col * j, top + 26, a + col * j, top + size)
            n = {
                "+One big task": 1,
                "+Three medium tasks": 3,
                "+Five small tasks": 5,
                "+Top three": 3,
            }.get(title, max(1, round((size - 26) / spacing)))
            for j in range(n):
                b = top + 26 + (size - 26) * (j + 1) / n
                line(a, b, a + u, b)
                if title.startswith("+"):
                    rect(a + 5, b - 15, 10, 10, edge=INK)
            if title == "Progress chart":
                for i in range(1, 16):
                    line(a + u * i / 16, top + 26, a + u * i / 16, top + size)
            top += size + 10

    def grid(items, top=126, cols=2):
        import math

        step = width / cols
        dy = min(90, (h - top - 38) / math.ceil(len(items) / cols))
        for i, (name, key) in enumerate(items):
            a = x + i % cols * step
            b = top + i // cols * dy
            if color_mode and dy >= 42:
                palette = [
                    "Work",
                    "Desk",
                    "Money",
                    "Dates",
                    "Emergency",
                    "Library",
                    "Home",
                ]
                group = key if isinstance(key, str) else key[0]
                if group in COLORS and (isinstance(key, str) or index[-1] != group):
                    tone = COLORS[group]
                else:
                    tone = COLORS[palette[(i // cols) % len(palette)]]
                tile = step - 7
                high = dy - 7
                rect(a, b, tile, high, tint(tone, 18))
                if high >= 63:
                    rect(a, b, tile, 4, tone)
                    rect(a + 9, b + 12, 31, 22, tone)
                    label(
                        a + 24, b + 27, f"{i+1:02}", 12, contrast(tone), 26, center=True
                    )
                    caption(a + 9, b + high - 15, name, 16, INK, tile - 16)
                else:
                    rect(a, b, 29, high, tone)
                    label(
                        a + 14,
                        b + high / 2 + 4,
                        f"{i+1:02}",
                        11,
                        contrast(tone),
                        25,
                        center=True,
                    )
                    caption(a + 36, b + high / 2 + 5, name, 15, INK, tile - 40)
            else:
                line(a, b + dy - 6, a + step - 10, b + dy - 6)
                label(a, b + dy * 0.57, f"{i+1:02}", 11, highlight)
                label(a + 26, b + dy * 0.57, name, 16, INK, step - 36)
            hit(key, a, b, step - 5, dy - 5)

    page("cover", "")
    display_end = date.fromisoformat(cfg.get("preview_end", cfg["end"]))
    if color_mode and cfg["cover"] == "Peaks":
        # Layered coastal landscape. Keep all page furniture inside both gutters.
        navy = "#102858"
        cream = "#FFF1CE"
        rect(0, 0, w, h, cream)
        full = w - 2 * GUTTER
        label(GUTTER, 65, cfg["brand"].upper(), 18, navy, full * 0.55)
        label(
            w - GUTTER - full * 0.32, 65, "PAPER PRO   /   COLOR", 12, navy, full * 0.32
        )
        line(GUTTER, 82, w - GUTTER, 82, navy)
        year = (
            str(begin.year)
            if begin.year == display_end.year
            else f"{begin.year} - {display_end.year}"
        )
        label(
            GUTTER, h * 0.232, year + " Planner", min(84, h * 0.10), navy, full, heading
        )
        period = f"{begin:%d %b}   -   {display_end:%d %b}"
        label(GUTTER, h * 0.232 + 36, cfg["owner"] or period, 18, navy, full)
        radius = min(w, h) * 0.147
        c.setFillColor("#FFB000")
        c.circle(w * 0.706, h * 0.558, radius, stroke=0, fill=1)

        def ridge(color, points):
            path = c.beginPath()
            path.moveTo(0, 0)
            for u, v in points:
                path.lineTo(w * u, h * (1 - v))
            path.lineTo(w, 0)
            path.close()
            c.setFillColor(color)
            c.drawPath(path, stroke=0, fill=1)

        ridge(
            "#FF7940",
            [
                (0, 0.54),
                (0.16, 0.46),
                (0.28, 0.50),
                (0.39, 0.45),
                (0.55, 0.53),
                (0.62, 0.49),
                (0.74, 0.54),
                (0.91, 0.44),
                (1, 0.47),
            ],
        )
        ridge(
            "#DA324E",
            [
                (0, 0.53),
                (0.23, 0.418),
                (0.31, 0.465),
                (0.36, 0.46),
                (0.58, 0.574),
                (0.76, 0.55),
                (0.88, 0.53),
                (1, 0.51),
            ],
        )
        ridge(
            "#7136A2",
            [
                (0, 0.61),
                (0.12, 0.55),
                (0.24, 0.56),
                (0.32, 0.54),
                (0.52, 0.62),
                (0.69, 0.58),
                (0.83, 0.51),
                (1, 0.455),
            ],
        )
        rect(0, 0.62 * h, w, 0.38 * h, "#098DA2")
        for i in range(13):
            size = w * (0.205 - 0.009 * i)
            rect(
                0.706 * w - size / 2 + sin(i * 4) * 0.016 * w,
                h * (0.624 + i * 0.011),
                size,
                2 + i % 3,
                "#FFE39C",
            )
        ridge(
            "#13469A",
            [
                (0, 0.49),
                (0.16, 0.575),
                (0.30, 0.607),
                (0.45, 0.695),
                (0.3, 0.717),
                (0.69, 0.812),
                (0.84, 0.88),
                (1, 0.86),
            ],
        )
        ridge(
            "#006352",
            [
                (0, 0.79),
                (0.35, 0.85),
                (0.69, 0.755),
                (0.59, 0.73),
                (0.84, 0.65),
                (1, 0.56),
            ],
        )
        ridge(
            navy,
            [
                (0, 0.655),
                (0.19, 0.735),
                (0.40, 0.789),
                (0.58, 0.816),
                (0.85, 0.738),
                (1, 0.70),
            ],
        )
        for a, b, z in [(0.33, 0.36, 11), (0.39, 0.34, 8), (0.43, 0.37, 6)]:
            for sign in (-1, 1):
                c.setStrokeColor(navy)
                c.setLineWidth(2)
                c.bezier(
                    a * w,
                    h * (1 - b),
                    a * w + sign * 3,
                    h * (1 - b) + 4,
                    a * w + sign * z * 0.7,
                    h * (1 - b) + 5,
                    a * w + sign * z,
                    h * (1 - b) + 5,
                )
        button(GUTTER, h - 91, full, 50, "Open dashboard   >", "desk", cream)
    else:
        rect(0, 0, w, h, accent)
        fg = contrast(accent)
        label(GUTTER, 72, cfg["brand"].upper(), 17, fg, w - 2 * GUTTER)
        label(
            GUTTER,
            153,
            cfg["owner"] or "Field notes",
            50,
            fg,
            w - 2 * GUTTER,
            heading,
        )
        label(
            GUTTER,
            194,
            f"{begin:%d %b %Y}   /   {display_end:%d %b %Y}",
            15,
            fg,
            w - 2 * GUTTER,
        )
        c.setStrokeColor(fg)
        for i in range(24):
            y = h * 0.55 + i * 7
            if cfg["cover"] == "Orbit":
                c.circle(w * 0.68, h * 0.61, 22 + 6 * i, fill=0)
            else:
                path = c.beginPath()
                path.moveTo(0, h - y)
                path.curveTo(
                    w * 0.22,
                    h - y + 152 - i * 2,
                    w * 0.28,
                    h - y - 130,
                    w * 0.54,
                    h - y + 10,
                )
                path.curveTo(
                    w * 0.76, h - y + 140, w * 0.84, h - y + 35, w, h - y + 94 - i * 2
                )
                c.drawPath(path)
        button(GUTTER, h - 95, w - 2 * GUTTER, 53, "Open dashboard   >", "desk", fg)
    hit("desk", GUTTER, 0, w - 2 * GUTTER, h - 100)
    page("desk", "Dashboard", sub=f"{begin}   /   {display_end}")
    tabs(
        [
            ("Calendar", "calendar"),
            ("Week", weeks[0]),
            ("Day", (begin, kinds[0])),
            ("Capture", ("capture", weeks[0])),
            *([("Finder", "finder")] if groups else []),
            *([("Clients", ("directory", 0))] if "Work" in groups else []),
        ],
        115,
    )
    grid(
        [(g, g) for g in groups] + [(s, (begin, s)) for s in kinds],
        170,
        3 if w > h else 2,
    )
    years = sorted({m.year for m in months})
    for yi, year in enumerate(years):

        def year_key(y):
            return "calendar" if y == years[0] else ("year", y)

        page(
            year_key(year),
            str(year),
            "Dates",
            year_key(years[yi - 1]) if yi else None,
            year_key(years[yi + 1]) if yi + 1 < len(years) else None,
        )
        cols = 3 if h > w else 4
        dx = width / cols
        dy = (h - 145) / (12 // cols)
        for m in [q for q in months if q.year == year]:
            a = x + (m.month - 1) % cols * dx
            b = 115 + (m.month - 1) // cols * dy
            button(a, b, dx - 4, 26, m.strftime("%B"), ("month", m), accent)
            cell = (dx - 6) / 7
            row = (dy - 33) / 7
            for col, d in enumerate(cal.monthdatescalendar(year, m.month)[0]):
                label(
                    a + (col + 0.5) * cell,
                    b + 27 + row * 0.7,
                    d.strftime("%a")[0],
                    10,
                    highlight,
                    center=True,
                )
            for r, dates in enumerate(cal.monthdatescalendar(year, m.month)):
                for col, d in enumerate(dates):
                    if d.month == m.month and begin <= d <= end:
                        y = b + 27 + (r + 1) * row
                        if shade(d):
                            rect(a + cell * col, y, cell - 1, row - 1, shade(d))
                        label(
                            a + (col + 0.5) * cell,
                            y + row * 0.73,
                            d.day,
                            11,
                            center=True,
                        )
                        hit((d, kinds[0]), a + cell * col, y, cell, row)

    def strip(d):
        chosen = [m for m in months if m.year == d.year]
        dx = width / len(chosen)
        for i, m in enumerate(chosen):
            button(
                x + i * dx,
                h - 42,
                dx,
                30,
                m.strftime("%b"),
                ("month", m),
                accent if d.month == m.month else PALE,
            )

    def links(m):
        nav = [
            ("Calendar", ("month", m)),
            ("Rolling", ("roll", m)),
            ("Review", ("review", m)),
        ]
        for title, kind in [
            ("One line", "Journal"),
            ("Thanks", "Gratitude"),
            ("Kitchen", "Meals"),
        ]:
            if kind in kinds:
                nav.append((title, (kind, m, "index")))
        return nav

    def nearby(seq, i):
        return (seq[i - 1] if i else None, seq[i + 1] if i + 1 < len(seq) else None)

    for i, m in enumerate(months):
        key = ("month", m)
        page(
            key,
            m.strftime("%B %Y"),
            "Dates",
            *nearby([("month", q) for q in months], i),
        )
        tabs(
            links(m),
            113,
            key,
        )
        rows = cal.monthdatescalendar(m.year, m.month)
        dy = (h - (348 if "Meals" in kinds else 228)) / len(rows)
        dx = (width - 42) / 7
        for j, d in enumerate(rows[0]):
            label(
                x + 49 + j * dx,
                174,
                d.strftime("%a"),
                12,
                COLORS["Desk"] if color_mode and d.weekday() >= 5 else INK,
            )
        for r, row in enumerate(rows):
            y = 187 + r * dy
            if row[0] in weeks:
                button(x, y, 41, dy - 2, "W" + str(weeks.index(row[0]) + 1), row[0])
            for j, d in enumerate(row):
                a = x + 42 + j * dx
                rect(a, y, dx, dy, shade(d), edge=RULE)
                if begin <= d <= end:
                    label(
                        a + 6,
                        y + 21,
                        d.day if d.month == m.month else d.strftime("%d %b"),
                        15,
                    )
                    if d in festival:
                        name = (
                            festival[d]
                            .replace(" (observed)", "*")
                            .replace("Martin Luther King Jr. Day", "MLK Day")
                            .replace(
                                "Juneteenth National Independence Day", "Juneteenth"
                            )
                            .replace("Washington's Birthday", "Presidents Day")
                        )
                        words = name.split()
                        lines = []
                        for word in words:
                            if (
                                lines
                                and stringWidth(
                                    lines[-1] + " " + word, "Helvetica-Bold", 9
                                )
                                < dx - 8
                            ):
                                lines[-1] += " " + word
                            else:
                                lines.append(word)
                        for j, part in enumerate(lines[: max(1, int((dy - 25) / 11))]):
                            label(a + 4, y + 34 + j * 11, part, 9, highlight, dx - 8)
                    if agenda.get(str(d)):
                        rect(a + dx - 10, y + 7, 5, 5, highlight)
                    hit((d, kinds[0]), a, y, dx, dy)
        if "Meals" in kinds:
            y = h - 157
            table("Occasions and guests", top=y, u=width * 0.49)
            a = x + width * 0.51
            for j, t in enumerate(["Week", "Planned", "Spent"]):
                label(a + j * width * 0.16, y + 11, t, 11, highlight)
            for j, row in enumerate(rows):
                b = y + 26 + 16 * j
                label(a, b, row[0].strftime("%b %d"), 10)
                line(a, b + 3, x + width, b + 3)
        for s, title in [
            ("Journal", "One line a day"),
            ("Gratitude", "Gratitude list"),
            ("Meals", "Meal planning"),
        ]:
            if s not in kinds:
                continue
            page(
                (s, m, "index"),
                title + "   /   " + m.strftime("%b %Y"),
                "Dates",
                *nearby([(s, mm, "index") for mm in months], i),
            )
            tabs(links(m), 113, (s, m, "index"))
            if s == "Journal":
                label(
                    x,
                    175,
                    "Tap a weekday for the full journal entry. Open Review for a monthly reflection.",
                    12,
                )
                for j, d in enumerate([day for day in days if day.replace(day=1) == m]):
                    col = j // 16
                    step = (h - 234) / 16
                    a = x + width / 2 * col
                    b = 190 + step * (j % 16)
                    button(a, b, 62, step - 2, d.strftime("%a %d"), (d, s))
                    line(a + 66, b + step - 2, a + width / 2 - 7, b + step - 2)
            elif s == "Gratitude":
                label(
                    x,
                    176,
                    "List people and things you appreciate. Choose a date, then Thanks for daily prompts.",
                    12,
                )
                table("People|Things", top=190, bottom=h - 90)
                tabs(
                    [
                        ("Start gratitude", (max(m, begin), s)),
                        ("Reflection", ("review", m)),
                    ]
                    + (
                        [("Mood grid", ("Health", "Year in pixels", 1))]
                        if "Health" in groups
                        else []
                    ),
                    h - 78,
                )
            else:
                tabs(
                    [
                        ("Week menu", ("menu", week(max(m, begin)))),
                        ("Grocery list", ("shop", week(max(m, begin)))),
                    ]
                    + [
                        (t, ("Home", t, 1))
                        for t in ("Meal ideas", "Kitchen stock", "Meal prep")
                        if "Home" in groups
                    ],
                    158,
                )
                sheet("Food budget", 202)
        for s, title, spec in [
            ("roll", "Rolling tasks", "+Action|Owner|Due;Carry forward"),
            ("review", "Reflection", "Highlights;Lessons;Next month"),
        ]:
            page(
                (s, m),
                title,
                "Dates",
                *nearby([(s, mm) for mm in months], i),
                sub=m.strftime("%B %Y"),
            )
            tabs(links(m), 113, (s, m))
            sheet("Rolling tasks" if s == "roll" else "Monthly review", bottom=h - 86)
            targets = [("Start week", week(max(m, begin)))]
            if s == "roll":
                targets.extend(
                    [
                        (label, ("Work", label, 1))
                        for label in ("Kanban", "Master list", "Priority matrix")
                        if "Work" in groups
                    ]
                )
            elif "Work" in groups:
                targets.extend(
                    [
                        (
                            "Quarter",
                            (
                                "Work",
                                "Quarterly goals",
                                min(copies, (m.month - 1) // 3 + 1),
                            ),
                        ),
                        ("Annual goals", ("Work", "Annual goals", 1)),
                    ]
                )
            if i + 1 < len(months):
                targets.append(("Next month", (s, months[i + 1])))
            tabs(targets, h - 77)
    for i, a in enumerate(weeks):
        page(
            a,
            f"{max(begin,a):%b %d} - {min(end,a+6*DAY):%b %d}",
            "Dates",
            *nearby(weeks, i),
        )
        wk = [("Planner", a), ("Capture", ("capture", a)), ("Review", ("reflect", a))]
        if "Meals" in kinds:
            wk += [("Menu", ("menu", a)), ("Shop", ("shop", a))]
        if "Health" in groups:
            wk.append(("Wellness", ("wellness", a)))
        wk.extend(
            [
                (m.strftime("%b"), ("month", m))
                for m in dict.fromkeys(
                    [max(a, begin).replace(day=1), min(a + 6 * DAY, end).replace(day=1)]
                )
            ]
        )
        tabs(wk, 113, a)
        for j in range(7):
            d = a + j * DAY
            if begin <= d <= end:
                dy = (h - 208) / 7
                b = 163 + j * dy
                button(
                    x,
                    b,
                    105,
                    dy - 4,
                    d.strftime("%a %d"),
                    (d, kinds[0]),
                    shade(d) or PALE,
                )
                label(
                    x + 115,
                    b + 19,
                    "   /   ".join(
                        ([festival[d]] if d in festival else [])
                        + agenda.get(str(d), [])
                    ),
                    12,
                    INK,
                    width - 121,
                )
                line(x + 111, b + dy - 5, x + width, b + dy - 5)
        page(
            ("reflect", a),
            "Weekly reflection",
            "Dates",
            *nearby([("reflect", q) for q in weeks], i),
            sub=max(a, begin).strftime("%b %d, %Y"),
        )
        tabs(wk, 113, ("reflect", a))
        sheet("Weekly review")
    for i, d in enumerate(days):
        for s in kinds:
            page(
                (d, s),
                f"{d:%A, %B} {d.day}, {d.year}",
                "Dates",
                *nearby_days(d, s, begin, end),
                sub=festival.get(d, ""),
            )
            strip(d)
            short = {"Gratitude": "Thanks", "Journal": "Diary", "Notes": "+Note"}
            tabs(
                [("Week", week(d))]
                + [(short.get(n, n.replace("Meet ", "M")), (d, n)) for n in kinds],
                113,
                (d, s),
            )
            entries = agenda.get(str(d), [])
            m = d.replace(day=1)
            contextual = [("Capture", ("capture", week(d)))]

            def tool(g, title):
                if g in groups:
                    contextual.append((title, (g, title, 1)))

            if s == "Plan":
                contextual.append(("Monthly list", ("roll", m)))
                tool("Work", "Focus sessions")
                tool("Work", "Kanban")
            elif s == "Tasks":
                contextual = [("Rolling list", ("roll", m))]
                for title in ("Master list", "Priority matrix"):
                    contextual.append(
                        (
                            title,
                            (
                                ("Work", title, 1)
                                if "Work" in groups
                                else ("task-tool", title)
                            ),
                        )
                    )
                tool("Productivity", "Next actions")
            elif s in ("Journal", "Gratitude", "Meals"):
                contextual = [
                    (
                        {
                            "Journal": "One line a day",
                            "Gratitude": "Gratitude list",
                            "Meals": "Budget",
                        }[s],
                        (s, m, "index"),
                    )
                ]
                if s == "Meals":
                    contextual.extend(
                        [
                            ("Weekly menu", ("menu", week(d))),
                            ("Shop", ("shop", week(d))),
                        ]
                    )
                    tool("Home", "Recipes")
                    tool("Home", "Kitchen stock")
                else:
                    contextual.append(("Review", ("review", m)))
                    tool("Health", "Year in pixels")
                    tool("Health", "Self care")
            elif s.startswith("Meet"):
                if "Work" in groups:
                    contextual.append(("Client list", ("directory", 0)))
                tool("Work", "Action index")
                tool("Work", "Project meetings")
                tool("Work", "Decisions")
            else:
                tool("Work", "Mind map")
                tool("Work", "Cornell notes")
                tool("Productivity", "Inbox")
            tabs(contextual, 155)
            if s == "Plan":
                half = (width - 16) / 2
                table(
                    [
                        ("+Top three", 3),
                        ("+Tasks", 5),
                        ("Notes", 3),
                        ("Today's win", 1),
                        ("Tomorrow", 1),
                    ],
                    top=200,
                    u=half,
                    bottom=h - 46,
                )
                a = x + half + 16
                rect(a, 200, half, 23, tint(COLORS["Desk"], 25) if color_mode else PALE)
                label(a + 6, 216, "TIME BLOCKS", 11)
                step = (h - 280) / (closes - opens)
                for j in range(closes - opens):
                    y = 223 + step * j
                    label(
                        a + 3,
                        y + min(16, step - 1),
                        f"{opens+j:02}",
                        min(11, step - 1),
                        highlight,
                    )
                    line(a, y + step, a + half, y + step)
            else:
                sheet(
                    (
                        "Meeting"
                        if s.startswith("Meet")
                        else "Day notes" if s == "Notes" else s
                    ),
                    200,
                )
            if entries:
                button(
                    x + width - 106,
                    62,
                    106,
                    33,
                    "Agenda " + str(len(entries)),
                    ("agenda", d),
                )
        if agenda.get(str(d)):
            entries = agenda[str(d)]
            for k in range(0, len(entries), 12):
                key = ("agenda", d) if not k else ("agenda", d, k)
                nxt = ("agenda", d, k + 12) if k + 12 < len(entries) else None
                prev = ("agenda", d, k - 12) if k > 12 else ("agenda", d) if k else None
                page(key, f"{d:%b %d}   /   Agenda", "Dates", prev, nxt)
                tabs(
                    [
                        ("Day", (d, kinds[0])),
                        ("Week", week(d)),
                        ("Capture", ("capture", week(d))),
                    ]
                    + [(t, (d, t)) for t in kinds if t in ("Tasks", "Notes", "Meet 1")],
                    113,
                )
                for j, v in enumerate(entries[k : k + 12]):
                    y = 181 + j * (h - 220) / 12
                    label(x, y, v, 14)
                    line(x, y + 9, x + width, y + 9)
    if "Tasks" in kinds and "Work" not in groups:
        for t in ("Master list", "Priority matrix"):
            page(("task-tool", t), t, "Dates")
            tabs(
                [
                    ("Calendar", "calendar"),
                    ("Master list", ("task-tool", "Master list")),
                    ("Matrix", ("task-tool", "Priority matrix")),
                    ("Capture", ("capture", weeks[0])),
                ],
                113,
                ("task-tool", t),
            )
            sheet(t)
    client_views = {
        "Clients": "Profile",
        "Project meetings": "Meetings",
        "Decisions": "Decisions",
        "Action index": "Actions",
        "Project plan": "Plan",
        "Meeting notebook": "Notes",
    }

    def client_list(i):
        return ("directory", (i - 1) // 10)

    def entry(g, s):
        return client_list(1) if (g, s) == ("Work", "Clients") else (g, s, 1)

    def client_page(s, i):
        page(
            ("Work", s, i),
            f"Client {i:03}   /   {client_views[s]}",
            "Work",
            ("Work", s, i - 1) if i > 1 else None,
            ("Work", s, i + 1) if i < clients else None,
        )
        tabs(
            [("Client list", client_list(i)), ("Work", "Work"), ("Finder", "finder")],
            113,
        )
        tabs(
            [(title, ("Work", view, i)) for view, title in client_views.items()],
            155,
            ("Work", s, i),
        )
        sheet(s, 200)

    for g, items in groups.items():
        page(g, g, g)
        button(x + width - 88, 60, 89, 33, "Finder", "finder")
        grid([(s, entry(g, s)) for s in items], cols=3 if len(items) > 18 else 2)
        for s in items:
            for i in range(1, copies + 1):
                if (g, s) == ("Work", "Clients"):
                    client_page(s, i)
                    continue
                page(
                    (g, s, i),
                    s,
                    g,
                    (g, s, i - 1) if i > 1 else None,
                    (g, s, i + 1) if i < copies else None,
                )
                tabs(
                    [(g, g), ("Finder", "finder")]
                    + (
                        [("Client", ("Work", "Clients", i))]
                        if g == "Work" and s in client_views
                        else []
                    )
                    + [(str(j), (g, s, j)) for j in range(1, copies + 1)],
                    113,
                    (g, s, i),
                )
                nav = [
                    (label, (group, label, j))
                    for group, label, j in related(groups, g, s, i)
                ]
                if g == "Health" and s in (
                    "Self care",
                    "Habits",
                    "Year in pixels",
                    "Wheel of life",
                ):
                    nav = [("Weekly index", "wellness")] + nav[:4]
                tabs(nav or [("Finder", "finder")], 155)
                if g in {"Home", "Emergency"} and s in REFERENCES:
                    lines = REFERENCES[s]
                    for j, (head, desc) in enumerate(lines):
                        y = 219 + j * (h - 246) / len(lines)
                        caption(x, y, head, 12, highlight, width * 0.24)
                        caption(x + width * 0.25, y, desc, 12, INK, width * 0.75)
                        line(x, y + 13, x + width, y + 13)
                elif g == "Health" and s == "Year in pixels":
                    pixels(
                        x,
                        199,
                        width,
                        h - 288,
                        lambda a, b, t: label(a, b, t, 10, INK, center=True),
                        lambda a, b, u, v: rect(a, b, u, v, edge=RULE),
                    )
                    label(
                        x, h - 58, "Mood key    /    Skip Feb 29 in non-leap years", 11
                    )
                elif g == "Health" and s == "Wheel of life":
                    r = min((h - 356) / 2, width * 0.32)
                    cx = x + width / 2
                    cy = 243 + r
                    for j, title in enumerate(
                        [
                            "Rest",
                            "Health",
                            "Family",
                            "Friends",
                            "Work",
                            "Money",
                            "Growth",
                            "Play",
                        ]
                    ):
                        dx, dy = cos(j * pi / 4), sin(j * pi / 4)
                        line(cx, cy, cx + r * dx, cy + r * dy)
                        label(
                            cx + (r + 30) * dx,
                            cy + (r + 24) * dy + 4,
                            title,
                            12,
                            center=True,
                        )
                    for j in range(1, 11):
                        c.circle(cx, h - cy, r * j / 10, stroke=1, fill=0)
                    label(
                        x,
                        h - 51,
                        "Score each area from 0 to 10. Join the marks to see the balance.",
                        12,
                    )
                elif g == "Home" and s == "Recipes" or g == "Library" and s == "Recipe":
                    label(
                        x,
                        212,
                        "Vegetarian    Vegan    Gluten-free    Dairy-free    Quick      /      Rating",
                        12,
                    )
                    stars(c, x + width - 85, h - 208)
                    sheet(s, 225)
                elif g == "Work" and s == "Mind map":
                    for j in range(8):
                        a = x + width / 2 + width * 0.35 * cos(j * pi / 4)
                        b = h / 2 + 50 + (h - 230) * 0.38 * sin(j * pi / 4)
                        line(x + width / 2, h / 2 + 50, a, b)
                        rect(a - 60, b - 25, 120, 50, WHITE, INK)
                    rect(x + width / 2 - 60, h / 2 + 25, 120, 50, PALE, INK)
                else:
                    sheet(s if g in GROUPS else "Custom", 200)
    if "Health" in groups:
        page("wellness", "Weekly check-ins", "Health")
        for j, d in enumerate(weeks):
            cols = 7 if len(weeks) > 60 else 6
            size = width / cols
            step = (h - 160) / ((len(weeks) + cols - 1) // cols)
            button(
                x + j % cols * size,
                116 + j // cols * step,
                size,
                step - 3,
                max(begin, d).strftime("%b %d"),
                ("wellness", d),
            )
        for i, d in enumerate(weeks):
            page(("wellness", d), max(begin, d).strftime("Week of %b %d, %Y"), "Health")
            tabs(
                [
                    ("Weeks", "wellness"),
                    ("Planner", d),
                    ("Review", ("reflect", d)),
                    ("Toolkit", ("Health", "Toolkit", 1)),
                    ("Habits", ("Health", "Habits", 1)),
                ],
                113,
            )
            sheet("Weekly wellness")
    for i, a in enumerate(weeks):
        for code, title in [("capture", "Quick capture")] + (
            [("menu", "Meal plan"), ("shop", "Shopping list")]
            if "Meals" in kinds
            else []
        ):
            page(
                (code, a),
                title + "   /   " + max(begin, a).strftime("%b %d"),
                "Dates",
                *nearby([(code, v) for v in weeks], i),
            )
            choices = [
                ("Week", a),
                ("Review", ("reflect", a)),
                ("Day", (max(begin, a), kinds[0])),
            ]
            if code == "capture":
                choices += [("Monthly list", ("roll", max(begin, a).replace(day=1)))]
                if "Productivity" in groups:
                    choices.append(("Inbox", ("Productivity", "Inbox", 1)))
                tabs(choices, 113)
                sheet("Quick capture")
            else:
                choices.extend([("Menu", ("menu", a)), ("Shop", ("shop", a))])
                if "Home" in groups:
                    choices.extend(
                        [
                            (t, ("Home", t, 1))
                            for t in ("Recipes", "Grocery route", "Kitchen stock")
                        ]
                    )
                tabs(choices, 113, (code, a))
                if code == "shop":
                    sheet("Shopping list")
                else:
                    for j in range(7):
                        d = a + j * DAY
                        dy = (h - 202) / 7
                        y = 160 + j * dy
                        if begin <= d <= end:
                            button(
                                x,
                                y,
                                78,
                                dy - 4,
                                d.strftime("%a %d"),
                                (d, "Meals"),
                                shade(d) or PALE,
                            )
                            for k, t in enumerate(
                                ["Breakfast", "Lunch", "Dinner", "Prep"]
                            ):
                                u = (width - 86) / 4
                                label(x + 86 + u * k, y + 12, t, 10, highlight)
                                line(
                                    x + 86 + u * k,
                                    y + dy - 5,
                                    x + 86 + u * (k + 1) - 6,
                                    y + dy - 5,
                                )
    if "Work" in groups:
        # Append the expansion so existing worksheet and day numbers stay stable.
        directories = [("directory", j) for j in range((clients + 9) // 10)]
        for j, key in enumerate(directories):
            page(
                key,
                "Client list",
                "Work",
                *nearby(directories, j),
                sub="Write names here. Tap a number for the client profile.",
            )
            button(x + width - 90, 60, 90, 33, "Work", "Work")
            for block in range(0, len(directories), 10):
                tabs(
                    [
                        (f"{n*10+1}-{min((n+1)*10,clients)}", directories[n])
                        for n in range(block, min(block + 10, len(directories)))
                    ],
                    113 + 42 * (block // 10),
                    key,
                )
            top = 161 if clients <= 100 else 202
            rect(x, top, width, 30, accent)
            for dx, t in [
                (7, "NO."),
                (55, "CLIENT"),
                (width * 0.52, "CONTACT"),
                (width * 0.81, "NEXT DATE"),
            ]:
                label(x + dx, top + 20, t, 11, contrast(accent))
            top += 30
            dy = (h - top - 49) / 10
            for row in range(10):
                i = 10 * j + row + 1
                if i > clients:
                    break
                y = top + row * dy
                button(x, y + 2, 46, dy - 4, f"{i:03}", ("Work", "Clients", i))
                for dx in (0.50, 0.79):
                    line(x + width * dx, y, x + width * dx, y + dy)
                line(x + 47, y + dy, x + width, y + dy)
        for i in range(copies + 1, clients + 1):
            for view in client_views:
                client_page(view, i)
    if groups:
        entries = sorted([(s, g) for g, items in groups.items() for s in items])
        chunks = [entries[i : i + 18] for i in range(0, len(entries), 18)]
        ids = ["finder"] + [("finder", j) for j in range(1, len(chunks))]
        for j, items in enumerate(chunks):
            page(
                ids[j],
                "Activity finder",
                "Desk",
                *nearby(ids, j),
                sub="Choose a title to open the first copy",
            )
            tabs(
                [
                    (block[0][0][:3] + " - " + block[-1][0][:3], ids[k])
                    for k, block in enumerate(chunks)
                ],
                113,
                ids[j],
            )
            grid([(s + "  /  " + g, entry(g, s)) for s, g in items], 165, 2)
    c.save()
    return buf.getvalue()


def nearby_days(d, s, begin, end):
    return ((d - DAY, s) if d > begin else None, (d + DAY, s) if d < end else None)


def edition(pair):
    from pathlib import Path

    start, side = pair
    suffix = " Left" if side == "Left" else ""
    Path(f"dist/InkFolio 2027 {start}{suffix}.pdf").write_bytes(
        build({"week": start, "hand": side, "holidays": "US"})
    )
    print("Built", start, side, flush=True)


if __name__ == "__main__":
    from concurrent.futures import ProcessPoolExecutor
    from itertools import product

    with ProcessPoolExecutor(max_workers=2) as pool:
        list(pool.map(edition, product(["Monday", "Sunday"], ["Right", "Left"])))
