import calendar
import math
import paper as p
from paper import page, tabs, field, form, text, link, line, box, teal, rust, wash, bold
from dated import meeting

# A number gives the available handwriting rows in a section.
layouts = {
    "Brief": [
        ("Project and sponsor", 1),
        ("Outcome and measures", 3),
        ("In scope|Out of scope", 3),
        ("Status   /   To do      Active      Done", 1),
        ("People and responsibilities", 4),
        ("Constraints and budget", 3),
    ],
    "Timeline": [
        ("Start|Finish|Budget", 1),
        ("Milestone|Owner|Deadline", 10),
        ("Dependencies and risks", 4),
    ],
    "Actions": [("+Action|Owner|Due", 13), ("Blocked by", 3)],
    "Delivery": [
        ("+Deliverable|Approved by|Date", 8),
        ("Results", 4),
        ("Lessons and next steps", 4),
    ],
    "Plan": [
        ("Income|Fixed costs|Savings|Available", 2),
        ("Category|Planned|Actual|Difference", 11),
        ("Bills due", 3),
    ],
    "Expenses": [("Date|Purchase|Category|Amount", 17)],
    "Savings": [("Goal|Target|Saved|Remaining", 6), ("Next deposit", 2)],
    "Review": [
        ("Income|Outflow|Difference", 2),
        ("What changed?", 4),
        ("Changes for next month", 4),
        ("Notes", 6),
    ],
    "Recipe": [
        ("Name", 1),
        ("Serves|Prep|Cook|Temperature", 1),
        ("+Ingredients|Amount", 6),
        ("Method", 6),
        ("Source and rating", 1),
    ],
    "Kitchen notes": [
        ("Variations and substitutions", 5),
        ("Storage and reheating", 3),
        ("Pairings", 3),
        ("Next time and notes", 5),
    ],
    "Profile": [
        ("Name|Species and breed|Born|Color", 1),
        ("Microchip and registration", 2),
        ("Vet and clinic|Phone and emergency", 1),
        ("Clinic address", 1),
        ("Allergies and conditions", 3),
        ("Insurance", 2),
        ("Care instructions", 2),
        ("Food brand|Treats", 1),
    ],
    "Health": [("Date|Vet and reason|Treatment|Return", 8), ("Vaccine|Given|Due", 6)],
    "Care": [
        ("Food|Amount|Time", 3),
        ("Medication|Dose|Schedule", 4),
        ("Date|Grooming|Exercise", 7),
    ],
    "Weight": [("Date|Weight|Diet|Notes", 17)],
    "Costs": [("Date|Service|Cost|Paid", 14), ("Total and budget", 2)],
    "Check-in": [
        ("Body and energy", 3),
        ("Mind and mood", 3),
        ("Support and connection", 3),
        ("Rest and recovery", 3),
        ("What do I need next?", 3),
    ],
    "Routine": [("+Morning", 5), ("+Evening", 5), ("+Weekly reset", 5)],
    "Reflection": [
        ("What helped?", 4),
        ("What drained me?", 4),
        ("Boundaries", 4),
        ("Next month", 4),
    ],
    "Notes": [("Notes", 17)],
    "Pet sitter": [
        ("Carer and dates|Backup contact", 2),
        ("Routine and habits", 4),
        ("Food brand|Portion|Treats", 2),
        ("Where to find supplies", 3),
        ("Emergency plan and contacts", 3),
    ],
    "Resources": [
        ("Document or tool|Location|Owner", 10),
        ("Access notes and dependencies", 5),
    ],
    "Bills": [
        ("+Paid / bill|Due date|Amount", 10),
        ("Income|Bills + savings|Left to spend", 2),
        ("Adjustments", 3),
    ],
    "Debt payoff": [
        ("Debt|Starting balance|Target", 2),
        ("Date|Payment|Interest|Remaining", 13),
    ],
    "Recurring": [
        ("Meeting series|Frequency|Next date|Group / no.", 12),
        ("Standing agenda", 3),
    ],
    "Action index": [("+Action|Meeting|Owner|Due", 17)],
    "Want to try": [("+Dish|Source|Category|Try on", 17)],
    "Toolkit": [
        ("What helps me recharge?", 3),
        ("Early warning signs", 3),
        ("People I can call", 3),
        ("Small steps for a hard day", 4),
        ("My reset routine", 2),
    ],
}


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
        form(layouts[label], top=198)
    elif label == "Meeting":
        meeting()
    elif label == "Wheel":
        wheel()
    elif label == "Habits":
        habits()
    elif label == "Savings":
        form(layouts[label], bottom=515)
        for i in range(6):
            text(48, 552 + i * 40, f"GOAL {i+1}", 10, bold, teal)
            for j in range(20):
                box(108 + j * 24, 536 + i * 40, 24, 21, edge=teal)
    else:
        form(layouts[label])


def indexed(book, labels, views, per=1):
    p.start("Library/" + book)
    tools = {
        "Recipes": ["Want to try", "Conversions", "Recipe guide"],
        "Selfcare": ["Year in pixels", "Weeks", "Toolkit"],
        "Undated Meetings": ["Recurring", "Action index"],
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
        page(tool, book, tool)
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
                form(
                    [
                        ("Week of|Intention", 1),
                        ("Day|Mood|Energy|Rest", 7),
                        ("What helped?", 3),
                        ("Next week", 3),
                    ]
                )
        else:
            draw(tool)
    for i, label in enumerate(labels):
        if per > 1:
            page(i, book, label, detail="Tap a number")
            for n in range(per):
                x, y = 48 + 284 * (n // 16), 125 + 41 * (n % 16)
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
                )
                tabs(
                    ([("Directory", i)] if per > 1 else [])
                    + [(s, (k, b)) for b, s in enumerate(views)]
                    + links,
                    active=(k, j),
                )
                draw(v)
    p.save()


organize = {
    "Inbox": [("+Sorted / capture|Moved to|Next step|When", 17)],
    "Clarify": [
        ("Desired outcome", 3),
        ("+Do now", 4),
        ("+Schedule", 4),
        ("+Delegate or file", 4),
    ],
    "Next actions": [("+Action|Context|Priority|Due", 17)],
    "Projects": [("Outcome|Next action|Deadline", 17)],
    "Waiting for": [("Request|Person|Sent|Follow up", 17)],
    "Someday": [("Idea|Revisit on", 17)],
    "Reference": [("Topic|Where to find it", 17)],
    "Weekly review": [
        ("+Clear inboxes and calendar", 3),
        ("+Review projects and waiting list", 4),
        ("Wins and lessons", 4),
        ("Next priorities", 3),
    ],
}
binder = {
    "Emergency contacts": "Name|Relationship|Phone|Backup",
    "Household members": "Name|Birth date|Contact|Needs",
    "Meeting places": "Location|Route|Contact",
    "Medical information": "Person|Condition|Allergy|Care team",
    "Medications": "Person|Medicine|Directions|Pharmacy",
    "Children and dependents": "Name|School|Pickup contacts",
    "Pet care": "Pet|Vet|Carer|Needs",
    "Home and utilities": "Service|Shutoff location|Phone",
    "Insurance": "Provider|Coverage|Policy reference|Phone",
    "Financial contacts": "Institution|Contact|Document location",
    "Legal documents": "Document|Location|Contact",
    "Vehicles": "Vehicle|Plate|Roadside service",
    "Emergency supplies": "+Item|Location|Replace by",
    "Evacuation plan": "+Step|Responsible person|Backup",
    "Health card": [
        ("Name|Born|Blood type|Organ donor", 1),
        ("Doctor|Insurance|Emergency contact", 2),
        ("Conditions and surgeries", 3),
        ("Allergies and medications", 3),
        ("If I cannot speak / wishes and contact", 3),
        ("Documents and care proxy", 2),
    ],
    "First aid kit": "+Supply|Quantity|Expires|Restock",
    "CPR basics": "CPR basics",
    "Final wishes": "Instructions and document locations",
}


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
            )
            a = (n - 1) // 8 * 8 + 1
            tabs(
                [(str(j), (s, j)) for j in range(a, min(a + 8, count + 1))],
                active=(s, n),
            )
            nav = (
                list(data)
                if book == "Productivity"
                else [
                    "Health card",
                    "First aid kit",
                    "CPR basics",
                    "Medical information",
                ]
            )
            tabs(
                [
                    (
                        t.replace("Weekly review", "Review").replace(
                            "Next actions", "Next"
                        ),
                        (t, 1),
                    )
                    for t in nav
                ],
                156,
                active=(s, 1),
            )
            form([(spec, 17)] if isinstance(spec, str) else spec, top=204)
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
        ["Brief", "Timeline", "Actions", "Meeting", "Resources", "Delivery", "Notes"],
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
