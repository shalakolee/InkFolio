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
        ("Scope", 4),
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
        ("Ingredients|Amount", 6),
        ("Method", 6),
        ("Source and rating", 1),
    ],
    "Kitchen notes": [
        ("Variations and substitutions", 5),
        ("Storage and reheating", 3),
        ("Pairings", 3),
        ("Notes", 5),
    ],
    "Profile": [
        ("Name|Species and breed|Born", 1),
        ("Microchip and registration", 2),
        ("Vet and emergency contacts", 3),
        ("Allergies and conditions", 3),
        ("Insurance", 2),
        ("Care instructions", 3),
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
}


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
    if label == "Meeting":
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
    page("home", book, book, detail="Directory")
    for i, label in enumerate(labels):
        y = 122 + i * 660 / len(labels)
        text(50, y + 21, f"{i+1:02}", 11, bold, rust)
        text(88, y + 22, label, 15, bold, teal)
        line(48, y + 660 / len(labels) - 4, 600, y + 660 / len(labels) - 4)
        link((i, 0) if per == 1 else i, 48, y, 552, 660 / len(labels) - 4)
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
                    + [(s, (k, b)) for b, s in enumerate(views)],
                    active=(k, j),
                )
                draw(v)
    p.save()


organize = {
    "Inbox": [("Captured idea or request|Next step|When", 17)],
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
            form([(spec, 17)] if isinstance(spec, str) else spec)
    p.save()


def build():
    months = list(calendar.month_name)[1:]
    indexed("Budget", months, ["Plan", "Expenses", "Savings", "Review", "Notes"])
    indexed(
        "Selfcare", months, ["Wheel", "Habits", "Routine", "Check-in", "Reflection"]
    )
    indexed(
        "Projects",
        [f"Project {i:02}" for i in range(1, 17)],
        ["Brief", "Timeline", "Actions", "Delivery", "Notes"],
    )
    indexed(
        "Pets",
        [f"Pet {i}" for i in range(1, 7)],
        ["Profile", "Health", "Care", "Weight", "Costs", "Notes"],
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
