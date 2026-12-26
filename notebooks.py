import calendar
import math
import paper as p
from paper import page, tabs, field, text, link, line, box, teal, rust, wash, bold

layouts = dict.fromkeys(
    [
        "Brief",
        "Timeline",
        "Actions",
        "Delivery",
        "Plan",
        "Expenses",
        "Savings",
        "Review",
        "Recipe",
        "Kitchen notes",
        "Profile",
        "Health",
        "Care",
        "Weight",
        "Costs",
        "Check-in",
        "Routine",
        "Reflection",
        "Notes",
        "Pet sitter",
        "Resources",
        "Bills",
        "Debt payoff",
        "Recurring",
        "Action index",
        "Want to try",
        "Toolkit",
    ]
)
REFERENCES = {
    "Recipe guide": [
        (
            "Start at the directory",
            "Select a category and write a dish beside a free number.",
        ),
        (
            "Open a recipe",
            "Tap that number. Circle any dietary tags that apply and fill the stars.",
        ),
        (
            "Ingredients",
            "Tick off ingredients as you prepare them. Record amounts and units.",
        ),
        ("Kitchen notes", "Add storage, serving ideas and changes for next time."),
        (
            "Want to try",
            "Save dishes and sources before assigning them a permanent number.",
        ),
        (
            "Conversions",
            "Use the kitchen reference for approximate US cooking volumes.",
        ),
    ],
    "Conversions": [
        ("US kitchen measures", "Approximate volumes for cooking"),
        ("1 teaspoon", "5 mL"),
        ("1 tablespoon", "3 teaspoons   /   15 mL"),
        ("1 fluid ounce", "2 tablespoons   /   30 mL"),
        ("1/4 cup", "4 tablespoons   /   60 mL"),
        ("1/3 cup", "80 mL"),
        ("1/2 cup", "8 tablespoons   /   120 mL"),
        ("3/4 cup", "180 mL"),
        ("1 cup", "16 tablespoons   /   240 mL"),
        ("Oven temperatures", "350 F = 177 C     /     400 F = 204 C"),
        ("Source", "NIST   /   Metric Kitchen, Cooking Measurement Equivalencies"),
    ],
    "CPR basics": [
        ("Hands-only CPR", "For a teen or adult you see suddenly collapse."),
        ("Check safety", "If safe, tap the shoulder and shout. Check breathing."),
        ("Call now", "No response? Call 911 in the US or the local emergency number."),
        ("Get help", "Put the phone on speaker. Send someone for an AED."),
        (
            "Start CPR",
            "Unresponsive and not breathing normally or only gasping? Push now.",
        ),
        (
            "Hand position",
            "Place the heel of one hand in the center of the chest, other hand on top.",
        ),
        (
            "Compress",
            "Keep arms straight. Press hard and fast, 100 to 120 times a minute.",
        ),
        (
            "Depth",
            "For adults aim for about 2 inches (5 cm). Let the chest fully recoil.",
        ),
        (
            "AED",
            "Turn it on as soon as it arrives. Follow prompts. Stand clear for analysis and shock.",
        ),
        (
            "Continue",
            "Resume CPR when prompted until normal breathing returns or responders take over.",
        ),
        (
            "Other emergencies",
            "For children, drowning or overdose, follow dispatcher instructions for CPR with breaths.",
        ),
        (
            "Reference",
            "American Red Cross and American Heart Association   /   Follow the dispatcher.",
        ),
    ],
}


def stars(canvas, x, y):
    canvas.saveState()
    canvas.setLineWidth(1)
    canvas.setStrokeColor(p.teal)
    for n in range(5):
        path = canvas.beginPath()
        for j in range(10):
            angle = j * math.pi / 5
            r = 7 if j % 2 == 0 else 3.4
            (path.moveTo if j == 0 else path.lineTo)(
                x + n * 18 + r * math.sin(angle), y + r * math.cos(angle)
            )
        path.close()
        canvas.drawPath(path)
    canvas.restoreState()


def pixels(a, b, width, height, write, outline):
    dx, dy = width / 13, height / 32
    for i in range(12):
        write(a + (i + 1.5) * dx, b + 0.7 * dy, calendar.month_abbr[i + 1])
    for j in range(31):
        write(a + dx / 2, b + (j + 1.7) * dy, str(j + 1))
        for i in range(12):
            if j < calendar.monthrange(2028, i + 1)[1]:
                outline(a + (i + 1) * dx, b + (j + 1) * dy, dx, dy)


def wheel():
    for i in range(8):
        angle = i * math.pi / 4

        def point(r):
            return 324 + r * math.cos(angle), 375 + r * math.sin(angle)

        line(324, 375, *point(165), teal)
        text(
            *point(198),
            ["Rest", "Health", "Family", "Friends", "Work", "Money", "Growth", "Play"][
                i
            ],
            12,
            bold,
            teal,
            "mid",
        )
    p.c.setStrokeColor(p.rule)
    for i in range(1, 11):
        p.c.circle(324, 489, 16.5 * i, stroke=1)
    field("Score each spoke from 0 to 10, then connect the marks", 600, 185)


def habits():
    for i in range(8):
        y = 172 + i * 77
        text(48, y + 12, f"HABIT   {i+1}", 11, bold, teal)
        line(110, y + 15, 600, y + 15)
        for j in range(31):
            x = 48 + j * 17.8
            text(x + 9, y + 33, j + 1, 9, bold, rust, "mid")
            box(x, y + 39, 17.8, 22, edge=p.rule)


def draw(label):
    if label in REFERENCES:
        for i, (head, desc) in enumerate(REFERENCES[label]):
            y = 182 + i * 49
            text(50, y, head.upper(), 11, bold, teal)
            text(50, y + 18, desc, 13, p.regular, limit=544)
            line(48, y + 27, 600, y + 27)
    elif label == "Year in pixels":
        pixels(
            48,
            168,
            552,
            540,
            lambda x, y, t: text(x, y, t, 10, bold, teal, "mid"),
            lambda x, y, w, h: box(x, y, w, h, edge=p.rule),
        )
        field("Mood color key    /    Skip Feb 29 in non-leap years", 720, 66, rows=1)
    elif label == "Recipe":
        text(
            48,
            181,
            "Circle   /   Vegetarian     Vegan     Gluten-free     Dairy-free     Quick",
            11,
            bold,
            teal,
        )
        text(459, 181, "Rating", 11)
        stars(p.c, 509, p.H - 177)
        p.activity(label, 198)
    elif label == "Meeting":
        p.activity("Meeting")
    elif label == "Wheel":
        wheel()
    elif label == "Habits":
        habits()
    else:
        p.activity(label)


def indexed(book, labels, views, per=1):
    p.start("Library/" + book)
    tools = {
        "Recipes": ["Want to try", "Conversions", "Recipe guide"],
        "Selfcare": ["Year in pixels", "Weeks", "Toolkit"],
        "Undated Meetings": ["Recurring", "Action index", "Quick capture"],
    }.get(book, [])
    links = [(s, s) for s in tools]
    page("home", book, book, detail="Directory")
    if tools:
        tabs(links)
    origin = 168 if tools else 122
    step = (782 - origin) / len(labels)
    for i, label in enumerate(labels):
        y = origin + i * step
        text(50, y + 21, f"{i+1:02}", 11, bold, rust)
        text(88, y + 22, label, 15, bold, teal)
        line(48, y + step - 4, 600, y + step - 4)
        link((i, 0) if per == 1 else i, 48, y, 552, step - 4)
    for tool in tools:
        page(tool, book, tool, home="Directory")
        tabs(links, active=tool)
        if tool == "Weeks":
            for i in range(53):
                x = 48 + i % 6 * 92
                y = 175 + i // 6 * 67
                tabs([(f"Week {i+1}", ("Week", i))], y, x=x, w=90)
            for i in range(53):
                page(
                    ("Week", i),
                    book,
                    f"Week {i+1}",
                    ("Week", i - 1) if i else None,
                    ("Week", i + 1) if i < 52 else None,
                )
                tabs(links)
                p.activity("Weekly wellness")
        else:
            draw(tool)
    for i, label in enumerate(labels):
        if per > 1:
            page(
                i,
                book,
                label,
                i - 1 if i else None,
                i + 1 if i + 1 < len(labels) else None,
                detail="Tap a number",
            )
            if links:
                tabs(links, 115)
            for n in range(per):
                x, y = 48 + 284 * (n // 16), 159 + 39 * (n % 16)
                box(x, y, 39, 34, wash)
                text(x + 19, y + 22, f"{n+1:02}", 12, bold, teal, "mid")
                line(x + 46, y + 34, x + 267, y + 34)
                link((i * per + n, 0), x, y, 267, 36)
        for n in range(per):
            k = i * per + n
            for j, v in enumerate(views):
                page(
                    (k, j),
                    book,
                    label + ("  /  %02d" % (n + 1) if per > 1 else ""),
                    (k - 1, j) if k else None,
                    (k + 1, j) if k + 1 < per * len(labels) else None,
                    detail=v,
                    month_links=(
                        [(calendar.month_abbr[n + 1], (n, j)) for n in range(12)]
                        if book in ("Budget", "Selfcare")
                        else None
                    ),
                    active=(k, j),
                )
                tabs(
                    (
                        [("Categories" if book == "Recipes" else "Groups", "home")]
                        if per > 1
                        else []
                    )
                    + [(s, (k, b)) for b, s in enumerate(views)]
                    + links,
                    active=(k, j),
                )
                if per > 1:
                    p.tabs([("Entry list", i)], 15, x=375, w=120)

                draw(book + " notes" if v == "Notes" else v)
    p.save()


organize = dict.fromkeys(
    [
        "Inbox",
        "Clarify",
        "Next actions",
        "Projects",
        "Waiting for",
        "Someday",
        "Reference",
        "Weekly review",
    ]
)
binder = dict.fromkeys(
    [
        "Emergency contacts",
        "Household members",
        "Meeting places",
        "Medical information",
        "Medications",
        "Children and dependents",
        "Pet care",
        "Home and utilities",
        "Insurance",
        "Financial contacts",
        "Legal documents",
        "Vehicles",
        "Emergency supplies",
        "Evacuation plan",
        "Health card",
        "First aid kit",
        "CPR basics",
        "Final wishes",
    ]
)


def emergency_links(name):
    clusters = [
        [
            "Household members",
            "Emergency contacts",
            "Children and dependents",
            "Pet care",
            "Health card",
        ],
        [
            "Health card",
            "Medical information",
            "Medications",
            "First aid kit",
            "CPR basics",
        ],
        [
            "Home and utilities",
            "Vehicles",
            "Meeting places",
            "Emergency supplies",
            "Evacuation plan",
        ],
        [
            "Insurance",
            "Financial contacts",
            "Legal documents",
            "Final wishes",
            "Health card",
        ],
    ]
    result = [name]
    for group in clusters:
        if name in group:
            result.extend(t for t in group if t not in result)
    if name == "Health card":
        return [
            "Health card",
            "Medical information",
            "Medications",
            "CPR basics",
            "Final wishes",
        ]
    return result


def sections(book, data, count):
    p.start("Library/" + book)
    page("home", book, book, detail="Sections")
    for i, s in enumerate(data):
        y = 120 + i * 660 / len(data)
        text(50, y + 24, f"{i+1:02}", 12, bold, rust)
        text(90, y + 24, s, 16, bold, teal)
        line(48, y + 34, 600, y + 34)
        link((s, 1), 48, y, 552, 36)
    for s, spec in data.items():
        if s == "CPR basics":
            page((s, 1), book, s)
            tabs(
                [(t, (t, 1)) for t in ("Health card", "First aid kit", s)],
                active=(s, 1),
            )
            draw(s)
            continue
        for n in range(1, count + 1):
            page(
                (s, n),
                book,
                s,
                (s, n - 1) if n > 1 else None,
                (s, n + 1) if n < count else None,
                detail=f"{n} of {count}",
                month_links=(
                    [(f"{q+1}-{q+8}", (s, q + 1)) for q in range(0, count, 8)]
                    if book == "Productivity"
                    else None
                ),
                active=(s, (n - 1) // 8 * 8 + 1),
            )
            a = (n - 1) // 8 * 8 + 1
            tabs(
                [(str(j), (s, j)) for j in range(a, min(a + 8, count + 1))],
                active=(s, n),
            )
            nav = list(data) if book == "Productivity" else emergency_links(s)
            tabs(
                [
                    (
                        t.replace("Weekly review", "Review").replace(
                            "Next actions", "Next"
                        ),
                        (t, 1 if t == "CPR basics" else n),
                    )
                    for t in nav
                ],
                156,
                active=(s, n),
            )
            p.activity(s, 204)
    p.save()


def build():
    months = list(calendar.month_name)[1:]
    indexed(
        "Budget",
        months,
        ["Plan", "Expenses", "Savings", "Bills", "Debt payoff", "Review", "Notes"],
    )
    indexed(
        "Selfcare", months, ["Wheel", "Habits", "Routine", "Check-in", "Reflection"]
    )
    indexed(
        "Projects",
        [f"Project {i:02}" for i in range(1, 17)],
        [
            "Brief",
            "Timeline",
            "Actions",
            "Meeting",
            "Resources",
            "Delivery",
            "Risk register",
            "Notes",
        ],
    )
    indexed(
        "Pets",
        [f"Pet {i}" for i in range(1, 7)],
        ["Profile", "Health", "Care", "Weight", "Costs", "Pet sitter", "Notes"],
    )
    indexed(
        "Recipes",
        [
            "Breakfast",
            "Soups",
            "Salads",
            "Starters",
            "Mains",
            "Sides",
            "Baking",
            "Desserts",
            "Drinks",
            "Other",
        ],
        ["Recipe", "Kitchen notes"],
        32,
    )
    indexed(
        "Undated Meetings",
        [f"Group {i:02}" for i in range(1, 13)],
        ["Meeting", "Notes"],
        32,
    )
    sections("Productivity", organize, 56)
    sections("Emergency Binder", binder, 4)
