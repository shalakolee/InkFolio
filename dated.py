import calendar
import holidays
from datetime import date, timedelta
from paper import (
    L,
    R,
    W,
    bold,
    regular,
    teal,
    rust,
    ink,
    rule,
    wash,
    text,
    line,
    box,
    link,
    tabs,
    page,
    field,
    form,
    start,
    save,
)

DAY = timedelta(days=1)
months = range(1, 13)
books = {
    "Ultimate": [
        "Plan",
        "Meet 1",
        "Meet 2",
        "Meet 3",
        "Meet 4",
        "Meet 5",
        "Tasks",
        "Notes",
    ],
    "Daily Planner": ["Plan", "Notes"],
    "Meeting Notes": ["Meet 1", "Meet 2", "Meet 3", "Meet 4", "Meet 5", "Notes"],
    "To-Do": ["Tasks"],
    "Daily Journal": ["Journal"],
    "Gratitude": ["Gratitude"],
    "Meals": ["Meals"],
}


def meeting(top=168):
    form(
        [
            ("Subject | Date and time", 1),
            ("Attendees|Location", 1),
            ("Agenda", 2),
            ("Discussion", 6),
            ("Decisions", 2),
            ("+Follow-up|Owner|Due", 3),
        ],
        top,
    )


def daily(kind):
    if kind == "Plan":
        field("+Top three", 168, 130, 48, 262, 3)
        field("+To do", 310, 179, 48, 262, 5)
        field("Notes", 502, 120, 48, 262, 3)
        field("Today's win", 635, 66, 48, 262, 1)
        field("Tomorrow", 714, 73, 48, 262, 1)
        field("Schedule", 168, 619, 328, 272, 18)
        for i in range(18):
            text(334, 214 + i * 33, f"{i+5:02}", 10, bold, rust)
            line(359, 209 + i * 33, 600, 209 + i * 33, rule, 0.35)
    elif kind == "Notes":
        form(
            [
                ("Mood|Weather|Water", 1),
                ("Quote of the day", 1),
                ("Meals and snacks", 2),
                ("Extra notes", 12),
            ]
        )
    elif kind.startswith("Meet"):
        meeting()
    elif kind == "Tasks":
        form(
            [
                ("+01    One big task", 1),
                ("+03    Medium tasks", 3),
                ("+05    Small tasks", 5),
                ("Brain dump|Waiting on", 2),
                ("+Tomorrow", 2),
            ]
        )
    elif kind == "Journal":
        form(
            [
                ("Mood   /   Energy   /   Weather", 1),
                ("What happened today?", 11),
                ("What I want to remember", 3),
                ("Tomorrow", 1),
            ]
        )
    elif kind == "Gratitude":
        form(
            [
                ("Morning    /    Three things I appreciate", 3),
                ("My intention", 2),
                ("An affirmation", 2),
                ("Evening    /    Three good moments", 3),
                ("What could make tomorrow better?", 3),
            ]
        )
    else:
        form(
            [
                ("Breakfast", 2),
                ("Lunch", 2),
                ("Dinner", 2),
                ("Snacks and water", 2),
                ("Prep for tomorrow  /  leftovers", 3),
                ("Food spending", 1),
            ]
        )


def build(year, first, book):
    kinds = books[book]
    cal = calendar.Calendar(first)
    festivals = holidays.US(years=[year])
    begin, end = date(year, 1, 1), date(year, 12, 31)
    anchor = begin - (begin.weekday() - first) % 7 * DAY
    weeks = [anchor + i * 7 * DAY for i in range((end - anchor).days // 7 + 1)]
    weekdays = [calendar.day_abbr[i] for i in cal.iterweekdays()]
    name = f"{year} {calendar.day_name[first]}"
    start(f"{name}/{book} {name}")

    def day(d, kind=kinds[0]):
        return f"{kind}:{d}" if d.year == year else None

    def week(d):
        return weeks[(d - anchor).days // 7]

    def header(key, title, prev=None, nxt=None, detail="", **options):
        page(
            key,
            book + "  /  " + str(year),
            title,
            prev,
            nxt,
            str(year),
            detail,
            **options,
        )

    def month(m):
        return f"m:{m}" if m in months else None

    header("home", str(year), detail=calendar.day_name[first] + " start")
    for m in months:
        x, y = L + (m - 1) % 3 * 190, 120 + (m - 1) // 3 * 171
        box(x, y, 172, 30, teal)
        text(x + 9, y + 20, calendar.month_name[m], 14, bold, "white")
        text(x + 162, y + 20, f"{m:02}", 11, regular, "white", "end")
        link(month(m), x, y, 172, 30)
        for j, label in enumerate(weekdays):
            text(x + 14 + j * 24, y + 45, label[0], 10, bold, rust, "mid")
        for i, row in enumerate(cal.monthdayscalendar(year, m)):
            for j, n in enumerate(row):
                if n:
                    a, b = x + 14 + j * 24, y + 61 + i * 18
                    text(a, b, n, 11, regular, ink, "mid")
                    link(day(date(year, m, n)), a - 12, b - 13, 24, 18)

    extras = {
        "Ultimate": ["Rolling tasks"],
        "To-Do": ["Rolling tasks"],
        "Daily Journal": ["One line a day", "Review"],
        "Meals": ["Food budget"],
        "Daily Planner": ["Goals"],
        "Gratitude": ["Review"],
        "Meeting Notes": ["Follow-ups"],
    }[book]
    tools = {
        "Meals": ["Meal ideas", "Kitchen stock"],
        "To-Do": ["Master list", "Priority matrix"],
        "Ultimate": ["Master list", "Priority matrix"],
        "Daily Journal": ["Guide"],
        "Gratitude": ["Guide"],
    }.get(book, [])
    for m in months:
        title = calendar.month_name[m]
        nav = [("Calendar", month(m))] + [(s, s + str(m)) for s in extras]
        nav += [(s, s) for s in tools]
        header(month(m), title, month(m - 1), month(m + 1), "Tap W for week")
        tabs(nav, active=month(m))
        rows = cal.monthdatescalendar(year, m)
        for j, label in enumerate(weekdays):
            text(119 + j * 74, 179, label.upper(), 11, bold, teal, "mid")
        for i, row in enumerate(rows):
            y = 190 + i * 76
            box(L, y, 32, 74, wash)
            text(64, y + 40, f"W{weeks.index(row[0])+1}", 10, bold, teal, "mid")
            link(row[0], L, y, 32, 74)
            for j, d in enumerate(row):
                x = 82 + j * 74
                box(x, y, 74, 76, edge=rule)
                if day(d):
                    text(
                        x + 6,
                        y + 19,
                        d.day if d.month == m else d.strftime("%d %b"),
                        13,
                        bold,
                        ink if d.month == m else rust,
                    )
                    if d in festivals:
                        words = festivals[d].replace(" (observed)", "*").split()
                        for idx, word in enumerate(words[:4]):
                            text(
                                x + 4,
                                y + 32 + idx * 11,
                                word[:12],
                                9,
                                regular,
                                rust,
                                limit=68,
                            )
                    link(day(d), x, y, 74, 76)
        top = 200 + len(rows) * 76
        if book == "Meals":
            field("Occasions & guests", top, 787 - top, L, 244)
            field("Week|Planned|Spent", top, 787 - top, 306, 294, len(rows))
            for i, row in enumerate(rows):
                text(
                    311,
                    top + 25 + (762 - top) * (i + 0.65) / len(rows),
                    row[0].strftime("%b %d"),
                    10,
                )
        else:
            field(
                (
                    "Gratitude list - people|Things"
                    if book == "Gratitude"
                    else "Important dates|Monthly focus"
                ),
                top,
                787 - top,
            )
        for s in extras:
            header(s + str(m), title, detail=s)
            tabs(nav, active=s + str(m))
            if s == "One line a day":
                for i in range(calendar.monthrange(year, m)[1]):
                    y = 170 + i * 20
                    text(
                        50,
                        y + 13,
                        date(year, m, i + 1).strftime("%a %d"),
                        11,
                        bold,
                        teal,
                    )
                    link(day(date(year, m, i + 1)), 48, y - 2, 52, 20)
                    line(104, y + 16, R, y + 16)
            elif s == "Review":
                form(
                    [
                        ("Best moments", 5),
                        ("Challenges", 4),
                        ("Lessons", 4),
                        ("Next month", 3),
                    ]
                )
            elif s == "Food budget":
                form(
                    [
                        ("Target|Spent|Balance", 1),
                        ("Week|Groceries|Dining out|Other", 6),
                        ("Adjustments", 6),
                    ]
                )
            else:
                form([("+Task|Owner or context|Due", 13), ("Carry forward", 3)])

    for i, a in enumerate(weeks):
        b, e = max(a, begin), min(a + 6 * DAY, end)
        header(
            a,
            f"{b:%b %d} - {e:%b %d}",
            weeks[i - 1] if i else None,
            weeks[i + 1] if a != weeks[-1] else None,
            f"Week {i+1:02}",
        )
        nav = [(calendar.month_name[m], month(m)) for m in sorted({b.month, e.month})]
        if book == "Meals":
            nav.append(("Prep & shopping", "shop" + str(a)))
        tabs(nav)
        for j in range(7):
            d, y = a + j * DAY, 169 + j * 88
            if day(d):
                box(L, y, 83, 81, wash)
                text(60, y + 23, d.strftime("%a").upper(), 12, bold, teal)
                text(60, y + 57, d.day, 25)
                link(day(d), L, y, 83, 81)
                if book == "Meals":
                    field("Breakfast|Lunch|Dinner|Snacks", y, 81, 140, 460, 2)
                else:
                    for k in range(1, 4):
                        line(142, y + 27 * k, R, y + 27 * k)
        if book == "Meals":
            header("shop" + str(a), "Shopping list", detail=f"Week {i+1:02}")
            tabs([("Weekly menu", a), ("Food budget", "Food budget" + str(b.month))])
            form(
                [
                    ("Budget|Actual|Remaining", 1),
                    ("+Groceries|Quantity|Cost", 10),
                    ("+Meal prep", 4),
                ]
            )

    for tool in tools:
        header(tool, tool)
        tabs([(s, s) for s in tools] + [("Year", "home")], active=tool)
        if tool == "Guide":
            lines = [
                "Tap a month name on the year page or tap a date to jump straight to it.",
                "Open a week with its W number. Tap a day label to write on its full page.",
                "Use the month strip below each day and the arrows to move through dates.",
                (
                    "For a short entry tap One line a day, then tap a weekday for the full journal."
                    if book == "Daily Journal"
                    else "Use the two lists below each calendar for people and things you appreciate."
                ),
                "Open Review from the month to reflect. A star marks an observed US holiday.",
            ]
            for i, t in enumerate(lines):
                text(50, 193 + i * 47, f"{i+1:02}", 12, bold, rust)
                text(84, 193 + i * 47, t, 13, regular, limit=512)
            field("My intentions", 435, 350)
        else:
            form(
                {
                    "Meal ideas": [("Breakfast|Lunch", 8), ("Dinner|Snacks", 8)],
                    "Kitchen stock": [
                        ("Item|Location|Quantity|Use by", 13),
                        ("+Restock", 3),
                    ],
                    "Master list": [("+Task|Priority|Due|Next step", 17)],
                    "Priority matrix": [
                        ("Do now|Schedule", 8),
                        ("Delegate|Eliminate", 8),
                    ],
                }[tool]
            )
    d = begin
    while d <= end:
        for kind in kinds:
            header(
                day(d, kind),
                f"{d:%A, %B} {d.day}",
                day(d - DAY, kind),
                day(d + DAY, kind),
                kind,
                month_links=[(calendar.month_abbr[m], month(m)) for m in months],
                active=month(d.month),
            )
            items = [(d.strftime("%b"), month(d.month)), ("Week", week(d))]
            items += [(s, day(d, s)) for s in kinds]
            if extras[0] == "Rolling tasks":
                items.append(("Monthly", "Rolling tasks" + str(d.month)))
            if kind == "Tasks":
                items += [("Master", "Master list"), ("Matrix", "Priority matrix")]
            if book in ("Gratitude", "Daily Journal", "Meals"):
                items += [(t, t) for t in tools]
            if book == "Daily Journal":
                items.append(("One line", "One line a day" + str(d.month)))
            items = [
                (s.replace("Meet ", "M") if len(items) > 8 else s, k) for s, k in items
            ]
            tabs(items, active=day(d, kind))
            daily(kind)
        d += DAY
    save()
