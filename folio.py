"""InkFolio Studio's self-contained, linked planner."""

from datetime import date, timedelta
from io import BytesIO
from calendar import Calendar
from math import cos, sin, pi
import re
import holidays
from reportlab import rl_config
from reportlab.pdfgen.canvas import Canvas
from reportlab.pdfbase.pdfmetrics import stringWidth
from notebooks import layouts, binder, organize

rl_config.useA85 = 0
DAY = timedelta(days=1)
GROUPS = {
    "Work": {
        "Annual goals": "Year and vision;Outcome|Measure|Deadline;Quarter|Milestone;Year in review",
        "Quarterly goals": "Quarter and focus;Goal|Measure|Owner;Month|Action;Results and adjustments",
        "Kanban": "Backlog|In progress|Done",
        "Recurring tasks": "Task|Frequency|Next due|Owner",
        "Priority matrix": "Do now|Schedule;Delegate|Eliminate",
        "Focus sessions": "Time block|Objective|Minutes|Result;Distractions and next steps",
        "Clients": "Client|Contact|Last meeting;Context and needs;Next step|Owner|Due",
        "Decisions": "Date and question;Options|Tradeoffs;Choice and reasoning;Review date and outcome",
        "Mind map": "",
        "Cornell notes": "Subject and date;Cues|Meeting notes;Summary and actions",
        "Project plan": "Outcome|Sponsor;Scope and budget;Milestone|Owner|Deadline;Risks;Deliverable|Status",
        "Meeting notebook": "Date|Attendees;Agenda;Discussion;Decisions;Follow-up|Owner|Due",
        "Weekly review": "Week and wins;What got in the way?;Carry forward;Next priorities",
        "Monthly review": "Month and milestones;Patterns to keep;Changes;Next month",
    },
    "Home": {
        "Family calendar": "Mon|Tue|Wed|Thu|Fri|Sat|Sun",
        "Chores": "Chore|Assigned to|Frequency|Done",
        "Children": "Child|Date;Appointment|Contact|Follow-up;Milestones and memories",
        "Home care": "Area|Maintenance|Due|Cost;Service contacts and notes",
        "Vehicle care": "Vehicle|Mileage;Date|Service|Cost|Next due",
        "Trips": "Destination|Dates|Budget;Itinerary|Booking;Packing list|Packed;Contacts",
        "Gifts": "Holiday|Recipient|Idea|Budget;Ordered|Wrapped|Delivered",
        "Pets": "Name|Breed|Chip;Vet and health;Date|Weight|Care|Cost",
        "Recipes": "Name|Serves|Prep;Ingredients|Amount;Method;Storage and rating",
        "Meal prep": "Menu and week;Groceries|Quantity|Cost;Prep list;Budget|Actual",
    },
    "Health": {
        "Medication": "Date|Medication|Dose|Time;Symptoms|Severity|Notes",
        "Sleep and mood": "Date|Hours|Mood|Energy;Patterns and triggers",
        "Training": "Date and goal;Exercise|Sets|Reps|Load;Recovery and progress",
        "Measurements": "Date|Weight|Waist|Hips;Progress chart",
        "Self care": "Morning routine;Evening routine;Needs and boundaries;What helped?",
        "Habits": "Habit|Mon|Tue|Wed|Thu|Fri|Sat|Sun",
        "Reading": "Title|Author|Progress;Key ideas;Favorite passages;Reflection",
    },
    "Money": {
        "Budget": "Income|Expenses|Balance;Category|Planned|Actual;Notes",
        "Recurring bills": "Service|Cost|Cycle|Renewal;Cancel or keep",
        "Debt payoff": "Debt|Rate|Balance|Payment;Date|Paid|Remaining",
        "Savings": "Goal|Target|Due;Date|Deposit|Balance;Next steps",
        "Transactions": "Date|Category|Amount|Notes",
    },
    "Productivity": organize,
    "Emergency": binder,
    "Library": layouts,
}
DAILY = ["Plan", "Tasks", "Journal", "Gratitude", "Meals"]
MODULES = DAILY + ["Meetings"] + list(GROUPS)
DEFAULTS = dict(
    start="2027-01-01",
    end="2027-12-31",
    week="Monday",
    owner="",
    brand="InkFolio",
    theme="Coastal",
    accent="",
    font="Serif",
    hand="Right",
    orientation="Portrait",
    spacing=32,
    meetings=2,
    opens=7,
    closes=20,
    holidays="",
    modules=MODULES,
    copies=4,
    cover="Peaks",
    personal="",
    business="",
)
INK = "#142834"
PALE = "#E8EFED"
RULE = "#A4B2B5"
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
    modules = cfg["modules"]
    kinds = [s for s in DAILY if s in modules]
    if "Meetings" in modules:
        kinds += ["Meet " + str(i + 1) for i in range(number("meetings", 1, 6))]
    if not kinds:
        kinds = ["Notes"]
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
        or {"Coastal": "#075952", "Minimal": "#222D31", "Colorful": "#303C86"}[theme]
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

    highlight = {"Minimal": INK, "Colorful": "#963750", "Coastal": "#974120"}[theme]
    heading = {
        "Serif": "Times-Roman",
        "Sans": "Helvetica-Bold",
        "Mono": "Courier-Bold",
    }[cfg["font"]]
    w, h = (864, 648) if cfg["orientation"] == "Landscape" else (648, 864)
    left = cfg["hand"] == "Left"
    x = 66 if left else 34
    width = w - 100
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
            c.setLineWidth(0.7)
        if color:
            c.setFillColor(color)
        c.rect(a, h - b - v, u, v, stroke=bool(edge), fill=bool(color))

    def line(a, b, r, s, color=RULE):
        c.setLineWidth(0.65)
        c.setStrokeColor(color)
        c.line(a, h - b, r, h - s)

    def label(
        a, b, s, size=12, color=INK, limit=width, font="Helvetica-Bold", center=False
    ):
        s = str(s).replace("\n", " ")
        size = max(9, min(size, limit * size / max(1, stringWidth(s, font, size))))
        if stringWidth(s, font, size) > limit:
            while s and stringWidth(s + "...", font, size) > limit:
                s = s[:-1]
            s += "..."
        c.setFillColor(color)
        c.setFont(font, size)
        (c.drawCentredString if center else c.drawString)(a, h - b, s)

    def hit(dest, a, b, u, v):
        if dest is not None:
            c.linkRect("", str(dest), (a, h - b - v, a + u, h - b), thickness=0)

    def button(a, b, u, v, title, dest, color=PALE):
        rect(a, b, u - 2, v, color)
        label(a + u / 2, b + v / 2 + 4, title, 13, contrast(color), u - 9, center=True)
        hit(dest, a, b, u - 2, v)

    def tabs(items, y, active=None):
        step = width / len(items)
        for i, (title, key) in enumerate(items):
            button(
                x + i * step, y, step, 35, title, key, accent if key == active else PALE
            )

    def page(key, title, section="Desk", prev=None, nxt=None, sub=""):
        if index:
            c.showPage()
        index.append(key)
        c.bookmarkPage(str(key))
        if key == "cover":
            return
        if key in ["desk", "calendar"] + list(groups):
            c.addOutlineEntry(title, str(key))
        label(
            x,
            36,
            cfg["brand"].upper() + "    /    " + section.upper(),
            12,
            highlight,
            width - 210,
        )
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
        line(x, 101, x + width, 101, INK)
        rail = [("Desk", "desk"), ("Dates", "calendar")] + [(k, k) for k in groups]
        d = min(90, (h - 52) / len(rail))
        for i, (name, target) in enumerate(rail):
            color = (
                accent
                if theme != "Colorful"
                else [accent, "#8C3F24", "#006158", "#71395B"][i % 4]
            )
            a = 9 if left else w - 53
            b = 24 + i * d
            rect(a, b, 43, d - 3, color if name == section else PALE)
            c.saveState()
            c.translate(a + 21, h - b - d / 2)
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

    def table(spec, top=163, a=x, u=width, bottom=h - 43):
        if isinstance(spec, str):
            spec = [(s, 1) for s in spec.split(";")]
        weights = sum(v for s, v in spec)
        free = bottom - top - 36 * len(spec)
        for title, weight in spec:
            size = 26 + weight * free / weights
            labels = title.lstrip("+").split("|")
            col = u / len(labels)
            rect(a, top, u, 26, PALE)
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
            line(a, b + dy - 6, a + step - 14, b + dy - 6)
            label(a, b + dy * 0.57, f"{i+1:02}", 11, highlight)
            label(a + 29, b + dy * 0.57, name, 16, INK, step - 48)
            hit(key, a, b, step - 5, dy - 5)

    page("cover", "")
    rect(0, 0, w, h, accent)
    fg = contrast(accent)
    label(44, 72, cfg["brand"].upper(), 17, fg, w - 88)
    label(44, 153, cfg["owner"] or "Field notes", 50, fg, w - 88, heading)
    display_end = date.fromisoformat(cfg.get("preview_end", cfg["end"]))
    label(44, 194, f"{begin:%d %b %Y}   /   {display_end:%d %b %Y}", 15, fg, w - 90)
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
    button(42, h - 95, w - 84, 53, "Open dashboard   >", "desk", fg)
    hit("desk", 0, 0, w, h - 100)
    page("desk", "Dashboard", sub=f"{begin}   /   {display_end}")
    tabs(
        [
            ("Calendar", "calendar"),
            ("Week", weeks[0]),
            ("Daily pages", (begin, kinds[0])),
        ],
        115,
    )
    grid(
        [(g, g) for g in groups] + [(s, (begin, s)) for s in kinds],
        170,
        3 if w > h else 2,
    )
    page("calendar", "Calendar", "Dates")
    grid(
        [(m.strftime("%B %Y"), ("month", m)) for m in months],
        cols=3 if len(months) > 16 else 2,
    )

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
            [
                ("Calendar", key),
                ("Rolling tasks", ("roll", m)),
                ("Reflection", ("review", m)),
            ],
            113,
            key,
        )
        rows = cal.monthdatescalendar(m.year, m.month)
        dy = (h - 228) / len(rows)
        dx = (width - 42) / 7
        for j, d in enumerate(rows[0]):
            label(x + 49 + j * dx, 174, d.strftime("%a"), 12, highlight)
        for r, row in enumerate(rows):
            y = 187 + r * dy
            if row[0] in weeks:
                button(x, y, 41, dy - 2, "W" + str(weeks.index(row[0]) + 1), row[0])
            for j, d in enumerate(row):
                a = x + 42 + j * dx
                rect(a, y, dx, dy, edge=RULE)
                if begin <= d <= end:
                    label(
                        a + 6,
                        y + 21,
                        d.day if d.month == m.month else d.strftime("%d %b"),
                        15,
                    )
                    if d in festival:
                        label(a + 4, y + 37, festival[d], 10, highlight, dx - 7)
                    if agenda.get(str(d)):
                        rect(a + dx - 10, y + 7, 5, 5, highlight)
                    hit((d, kinds[0]), a, y, dx, dy)
        for s, title, spec in [
            ("roll", "Rolling tasks", "+Action|Owner|Due;Carry forward"),
            ("review", "Reflection", "Highlights;Lessons;Next month"),
        ]:
            page((s, m), title, "Dates", sub=m.strftime("%B %Y"))
            tabs([(m.strftime("%B"), key)], 113)
            table(spec)
    for i, a in enumerate(weeks):
        page(
            a,
            f"{max(begin,a):%b %d} - {min(end,a+6*DAY):%b %d}",
            "Dates",
            *nearby(weeks, i),
        )
        tabs(
            [
                ("Month", ("month", max(a, begin).replace(day=1))),
                ("Week review", ("reflect", a)),
            ],
            113,
        )
        for j in range(7):
            d = a + j * DAY
            if begin <= d <= end:
                dy = (h - 208) / 7
                b = 163 + j * dy
                button(x, b, 105, dy - 4, d.strftime("%a %d"), (d, kinds[0]))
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
        page(("reflect", a), "Weekly reflection", "Dates")
        tabs([("Back to week", a)], 113)
        table(GROUPS["Work"]["Weekly review"])
    for i, d in enumerate(days):
        for s in kinds:
            page(
                (d, s),
                f"{d:%A, %B} {d.day}, {d.year}",
                "Dates",
                *nearby_days(d, s, begin, end),
                sub=festival.get(d, ""),
            )
            tabs(
                [("Month", ("month", d.replace(day=1))), ("Week", week(d))]
                + [(n, (d, n)) for n in kinds],
                113,
                (d, s),
            )
            entries = agenda.get(str(d), [])
            if s == "Plan":
                half = (width - 16) / 2
                table([("+Top three", 1), ("+Tasks", 2), ("Notes", 2)], u=half)
                a = x + half + 16
                rect(a, 163, half, 26, PALE)
                label(a + 6, 181, "TIME BLOCKS", 11)
                step = (h - 241) / (closes - opens)
                for j in range(closes - opens):
                    y = 189 + step * j
                    label(
                        a + 3,
                        y + min(16, step - 1),
                        f"{opens+j:02}",
                        min(11, step - 1),
                        highlight,
                    )
                    line(a, y + step, a + half, y + step)
            else:
                spec = {
                    "Tasks": [
                        ("+One big task", 1),
                        ("+Three medium tasks", 3),
                        ("+Five small tasks", 5),
                        ("Carry forward", 2),
                    ],
                    "Meals": "Breakfast;Lunch;Dinner;Snacks and water;Prep and budget",
                    "Journal": "Mood;Today;Remember;Tomorrow",
                    "Gratitude": "Morning gratitude;Intention;Evening highlights;Tomorrow",
                    "Notes": "Notes",
                }.get(s, GROUPS["Work"]["Meeting notebook"])
                table(spec)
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
                tabs([("Day", (d, kinds[0]))], 113)
                for j, v in enumerate(entries[k : k + 12]):
                    y = 181 + j * (h - 220) / 12
                    label(x, y, v, 14)
                    line(x, y + 9, x + width, y + 9)
    for g, items in groups.items():
        page(g, g, g)
        grid([(s, (g, s, 1)) for s in items], cols=3 if len(items) > 18 else 2)
        for s, spec in items.items():
            for i in range(1, copies + 1):
                page(
                    (g, s, i),
                    s,
                    g,
                    (g, s, i - 1) if i > 1 else None,
                    (g, s, i + 1) if i < copies else None,
                )
                tabs(
                    [(g, g)] + [(str(j), (g, s, j)) for j in range(1, copies + 1)],
                    113,
                    (g, s, i),
                )
                if s == "Mind map":
                    for j in range(8):
                        a = w / 2 + width * 0.35 * cos(j * pi / 4)
                        b = h / 2 + 50 + (h - 230) * 0.38 * sin(j * pi / 4)
                        line(w / 2, h / 2 + 50, a, b)
                        rect(a - 60, b - 25, 120, 50, WHITE, INK)
                    rect(w / 2 - 60, h / 2 + 25, 120, 50, PALE, INK)
                else:
                    table(spec)
    c.save()
    return buf.getvalue()


def nearby_days(d, s, begin, end):
    return ((d - DAY, s) if d > begin else None, (d + DAY, s) if d < end else None)


if __name__ == "__main__":
    from pathlib import Path

    for start in ["Monday", "Sunday"]:
        Path(f"dist/InkFolio 2027 {start}.pdf").write_bytes(build({"week": start}))
