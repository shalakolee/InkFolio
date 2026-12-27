"""Portrait vector stationery. Coordinates measured down from the top edge."""

from pathlib import Path
from reportlab.pdfgen.canvas import Canvas
from reportlab.pdfbase.pdfmetrics import stringWidth

ink, teal, rust, rule, wash = "#152932", "#005954", "#963A17", "#778695", "#D7E7FA"
bold, serif, regular = "Helvetica-Bold", "Times-Roman", "Helvetica"
L, R, W, H = 48, 600, 552, 864


# Paper Pro Color. Both edges stay free for the floating toolbars.
GUTTER = 66
COLORS = dict(
    Desk="#1247C5",
    Dates="#C84400",
    Work="#6323B5",
    Home="#358012",
    Health="#CD252F",
    Money="#007451",
    Emergency="#A30039",
    Productivity="#F5B900",
    Library="#0064BA",
    Personal="#A12070",
    Business="#3545A0",
)
BOOKS = {
    "Projects": "Work",
    "Meeting Notes": "Work",
    "Undated Meetings": "Work",
    "Selfcare": "Health",
    "Budget": "Money",
    "Pets": "Home",
    "Recipes": "Home",
    "Meals": "Home",
    "Emergency Binder": "Emergency",
    "To-Do": "Productivity",
    "Daily Journal": "Library",
    "Gratitude": "Health",
    "Ultimate": "Desk",
}
RAMP = ["#C32235", "#E56500", "#F5BE00", "#009065", "#0957C2"]


def tint(color, percent=22):
    return "#" + "".join(
        f"{round(255+(int(color[i:i+2],16)-255)*percent/100):02X}" for i in (1, 3, 5)
    )


def on_color(color):
    return (
        ink
        if sum(
            int(color[i : i + 2], 16) * v for i, v in [(1, 0.30), (3, 0.59), (5, 0.11)]
        )
        > 148
        else "#FFFFFF"
    )


def date_fill(d, holidays):
    if d in holidays:
        return "#FFBCC6"
    return "#BCDFFF" if d.weekday() >= 5 else None


def start(path):
    global c, keys
    path = Path("dist") / path
    path.parent.mkdir(exist_ok=True, parents=True)
    c = Canvas(
        str(path.with_suffix(".pdf")), pagesize=(648, H), invariant=1, pageCompression=1
    )
    c.setTitle(path.name)
    c.setAuthor("InkFolio")
    keys = set()


def text(x, y, s, size=12, font=bold, color=ink, align="left", limit=552):
    s = str(s)
    size = min(size, size * limit / max(1, stringWidth(s, font, size)))
    assert size >= 7, (s, size)
    c.setFillColor(color)
    c.setFont(font, size)
    {"left": c.drawString, "mid": c.drawCentredString, "end": c.drawRightString}[align](
        x, H - y, s
    )


def line(x, y, a, b, color=rule, weight=1.05):
    c.setStrokeColor(color)
    c.setLineWidth(weight)
    c.line(x, H - y, a, H - b)


def box(x, y, w, h, fill=None, edge=None):
    if fill:
        c.setFillColor(fill)
    if edge:
        c.setLineWidth(1.05)
        c.setStrokeColor(edge)
    c.rect(x, H - y - h, w, h, stroke=bool(edge), fill=bool(fill))


def link(key, x, y, w, h):
    if key is not None:
        assert 0 <= x < x + w <= 649 and 0 <= y < y + h <= H
        c.linkRect("", str(key), (x, H - y - h, x + w, H - y), thickness=0)


def tabs(items, y=119, active=None, x=L, w=W):
    step = w / len(items)
    for i, (label, key) in enumerate(items):
        a = x + i * step
        box(a, y, step - 2, 33, c.hue if key == active else tint(c.hue, 25))
        text(
            a + step / 2 - 1,
            y + 21,
            label,
            11,
            bold,
            on_color(c.hue) if key == active else ink,
            "mid",
            step - 7,
        )
        link(key, a, y, step - 2, 33)


def page(
    key,
    book,
    title,
    prev=None,
    nxt=None,
    home="Index",
    detail="",
    month_links=None,
    active=None,
):
    assert key not in keys, key
    if keys:
        c.showPage()
    # Scale the stationery and relative link rectangles together on each page.
    c.transform(0.92, 0, 0, 1, 26, 0)
    topic = book.split("  /")[0]
    c.hue = COLORS[BOOKS.get(topic, topic if topic in COLORS else "Dates")]
    box(L, 11, W, 41, tint(c.hue, 26))
    box(L, 53, W, 5, c.hue)
    keys.add(key)
    c.bookmarkPage(str(key))
    if len(keys) == 1 or str(key).startswith("m:"):
        c.addOutlineEntry(title, str(key))
    for i, h in enumerate([11, 17, 14]):
        box(L + 4 + 6 * i, 40 - h, 4, h, RAMP[i + 1])
    text(74, 39, "INKFOLIO    /    " + book.upper(), 11, bold, ink, limit=300)
    link("home", L, 11, 320, 40)
    tabs([(home, "home")], 15, "home", 500, 102)
    line(L, 57, R, 57, ink, 1.1)
    text(L, 98, title, 36, serif, limit=365 if detail else W)
    text(R, 95, detail.upper(), 11, bold, rust, "end", 170)
    if month_links:
        tabs(month_links, 805, active)
        tabs([("<", prev), (">", nxt)], 15, x=382, w=108)
        return
    line(L, 807, R, 807, ink)
    for x, label, dest in [
        (94, "<   Previous", prev),
        (324, home, "home"),
        (554, "Next   >", nxt),
    ]:
        if dest is not None:
            text(x, 832, label, 12, bold, teal, "mid")
            link(dest, x - 46, 809, 92, 40)
    text(442, 832, f"{len(keys):03}", 11, regular, ink, "mid")


def field(title, y, height, x=L, w=W, rows=None):
    check = title.startswith("+")
    labels = title.lstrip("+").split("|")
    step = w / len(labels)
    box(x, y, w, 25, tint(c.hue, 28))
    for i, label in enumerate(labels):
        text(x + i * step + 7, y + 17, label.upper(), 10.5, bold, ink, limit=step - 12)
        if i:
            line(x + i * step, y + 25, x + i * step, y + height)
    rows = rows or max(1, int((height - 25) / 30))
    for i in range(1, rows + 1):
        b = y + 25 + (height - 25) * i / rows
        line(x, b, x + w, b)
        if check:
            box(x + 5, b - 21, 11, 11, edge=teal)


def form(spec, top=168, bottom=787):
    units = sum(n for _, n in spec)
    step = (bottom - top - 25 * len(spec) - 12 * (len(spec) - 1)) / units
    assert step >= 20, spec
    for title, n in spec:
        field(title, top, 25 + n * step, rows=n)
        top += 37 + n * step


def save():
    c.save()


# Worksheet rows have relative heights. Each panel can have its own width,
# line count and writing surface. Keep this renderer in paper.py so older
# launchers can load it using their original allowlist of modules.


def row(height, *parts):
    return (height, parts)


def pad(title, weight=1, style="lines", count=0):
    return title, weight, style, count


def todo(title, weight=1, count=0):
    return pad(title, weight, "check", count)


def log(headers, ratios, count=0, check=False):
    return pad(headers, 1, ("checked:" if check else "ledger:") + ratios, count)


def split(a, b, h=3, ratio=1):
    return row(h, pad(a, ratio), pad(b))


def mark(title, n=10):
    return pad(title, 1, "track", n)


def chart(title):
    return pad(title, 1, "chart")


def note(title, weight=1):
    return pad(title, weight, "grid")


def numbered(title, n=0, weight=1):
    return pad(title, weight, "numbers", n)


def metrics(*titles):
    return row(2, *(pad(t, count=1) for t in titles))


def scale(title):
    return pad(title, 1, "scale")


def flow(title):
    return pad(title, 1, "steps")


def ruled(title, h=5):
    return row(h, pad(title))


def register(headers, ratios, h=10, check=False):
    return row(h, log(headers, ratios, check=check))


def checkgrid(title):
    return pad(title, 1, "week")


# Dedicated activity designs. Rows combine independent writing areas, with
# ratios reflecting the space needed for names, dates, amounts and actions.
SHEETS = {
    "Annual goals": [
        metrics("Year", "Guiding principle", "Measure of success"),
        row(3, numbered("Three outcomes", 3), pad("Why these matter")),
        split("Q1   /   Foundation", "Q2   /   Progress"),
        split("Q3   /   Adjust", "Q4   /   Finish"),
        row(2, mark("Year progress", 12), pad("Year in review")),
    ],
    "Quarterly goals": [
        metrics("Quarter", "Owner", "Target"),
        row(4, numbered("Milestones", 3, 2), todo("Evidence")),
        row(4, pad("Month 01"), pad("Month 02"), pad("Month 03")),
        row(2, mark("13 weeks", 13), pad("Results and adjustments")),
    ],
    "Kanban": [
        metrics("Project", "Sprint dates", "Work in progress limit"),
        row(12, *(pad(t, 1, "cards", 5) for t in ("Backlog", "In progress", "Done"))),
        split("Blockers", "Next handoff", 2, 2),
    ],
    "Recurring tasks": [
        metrics("Routine", "Cycle", "Next due"),
        row(8, checkgrid("Task")),
        register("Task or exception|Frequency|Owner|Due", "4222", 5),
    ],
    "Priority matrix": [
        row(
            6,
            todo("01   Do now   /   urgent + important"),
            todo("02   Schedule   /   important"),
        ),
        row(6, pad("03   Delegate   /   urgent"), pad("04   Eliminate   /   neither")),
        split("First move", "Delegate to", 2, 2),
    ],
    "Focus sessions": [
        metrics("Objective", "Start", "Finish"),
        row(2, mark("Focus rounds", 6), pad("Reward or break")),
        register("Time block|Intention|Minutes|Result", "2423", 7),
        row(4, pad("Distractions"), todo("Next steps")),
    ],
    "Clients": [
        metrics("Client", "Contact", "Last meeting"),
        split("Context and needs", "Key people", 4, 1.6),
        register("Touchpoint|Date|Outcome", "424", 5),
        register("Next step|Owner|Due", "532", 4, True),
    ],
    "Decisions": [
        split("Decision to make", "Date and owner", 2, 2),
        register("Option|Benefit|Tradeoff", "343", 5),
        row(4, pad("Choice and reasoning", 2), note("Assumptions")),
        split("Review date and trigger", "Actual outcome", 3),
    ],
    "Cornell notes": [
        metrics("Subject", "Date", "Speaker"),
        row(11, pad("Cues", 1), pad("Meeting notes", 2.6)),
        row(4, pad("Summary", 2), todo("Actions")),
    ],
    "Project plan": [
        metrics("Project", "Sponsor", "Deadline"),
        row(2, pad("Budget"), pad("Status   /   To do     Active     Done", 2)),
        split("Outcome", "Success measures", 3),
        split("In scope", "Out of scope", 3),
        register("People|Responsibilities|Constraints", "343", 5),
    ],
    "Resources": [
        split("Project", "Access owner", 2, 2),
        register("Document or tool|Location|Owner", "442", 9),
        row(3, pad("Access notes"), todo("Dependencies")),
    ],
    "Project meetings": [
        metrics("Project", "Date", "Location"),
        split("People", "Purpose", 2),
        row(4, todo("Agenda"), pad("Decisions", 1.3)),
        register("Actions|Owner|Due", "532", 5, True),
    ],
    "Recurring": [
        metrics("Series", "Frequency", "Next date"),
        row(4, numbered("Standing agenda"), pad("Participants")),
        register("Meeting series|Cadence|Next date|Group / no.", "4222", 7),
        split("Changes", "Carryover", 2),
    ],
    "Action index": [
        metrics("Meeting / group", "Owner", "Review by"),
        register("Action|Meeting|Owner|Due", "5222", 10, True),
        row(3, pad("Waiting on"), todo("Escalate")),
    ],
    "Master list": [
        row(2, pad("Focus", 2), pad("Review date")),
        register("Task|Priority|Due|Next step", "4224", 11, True),
        row(3, todo("Delegate"), todo("Schedule"), pad("Drop")),
    ],
    "Meeting notebook": [
        row(2, pad("Subject", 2), pad("Date and time")),
        split("Attendees", "Location", 2, 2),
        row(3, todo("Agenda"), pad("Decisions", 1.4)),
        ruled("Discussion and notes", 5),
        register("Follow-up|Owner|Due", "532", 4, True),
    ],
    "Weekly review": [
        metrics("Week of", "Best outcome", "Unfinished"),
        row(
            3,
            todo("Clear inboxes and calendar"),
            todo("Review projects and waiting list"),
        ),
        split("Wins and lessons", "What got in the way?", 4),
        row(4, todo("Carry forward"), numbered("Next priorities", 3)),
    ],
    "Monthly review": [
        split("Month and milestones", "Progress", 2, 2),
        row(3, mark("Goal progress"), pad("What changed?")),
        split("Highlights", "Lessons", 4),
        row(4, pad("Patterns to keep"), todo("Next month")),
    ],
    "Risk register": [
        metrics("Project", "Review date", "Lead"),
        row(6, pad("Impact vs likelihood", 1, "risk"), numbered("Risk key", 5)),
        register("Risk|Mitigation|Owner|Trigger", "2422", 6),
        ruled("Contingency plan", 2),
    ],
    "Family calendar": [
        metrics("Week of", "Household", "Shared priority"),
        row(10, pad("Day|Morning|Afternoon|Evening", 1, "family")),
        row(3, todo("Pickups and rides"), pad("Together time")),
    ],
    "Chores": [
        split("Household", "Week of", 2, 2),
        row(8, checkgrid("Chore and owner")),
        register("Occasional job|Assigned to|Due", "532", 4, True),
    ],
    "Children": [
        metrics("Child", "Date", "Age"),
        split("Milestones and memories", "Sketch or keepsake", 5, 1.5),
        register("Appointment|Contact|Follow-up", "433", 5),
        row(3, todo("Pack or prepare"), pad("Questions")),
    ],
    "Home care": [
        metrics("Area", "Season", "Budget"),
        register("Maintenance|Last done|Due|Cost", "4222", 7, True),
        row(4, pad("Service contacts", 1.4), note("Parts and sizes")),
        ruled("Warranty and reference", 2),
    ],
    "Vehicle care": [
        metrics("Vehicle", "Mileage", "Plate"),
        row(3, pad("Next service"), pad("Due at mileage"), pad("Estimated cost")),
        register("Date|Odometer|Service|Cost|Next due", "22422", 7),
        split("Shop and contact", "Parts and notes", 3),
    ],
    "Trips": [
        metrics("Destination", "Dates", "Budget"),
        row(5, flow("Itinerary"), pad("Bookings and references")),
        row(4, todo("Packing list"), pad("Local contacts")),
        split("Travel documents", "Transport", 3),
    ],
    "Packing": [
        metrics("Trip", "Departure", "Bags"),
        row(6, todo("Carry-on"), todo("Checked bag")),
        row(4, todo("Documents and tickets"), todo("Tech and chargers")),
        row(3, todo("Before leaving home"), pad("Bring back")),
    ],
    "Gifts": [
        split("Occasion", "Budget", 2, 2),
        register("Recipient|Idea|Budget|Actual", "3422", 6),
        row(6, pad("Gift|Ordered|Wrapped|Delivered", 1, "gift")),
        split("Send by", "Thank-you notes", 2),
    ],
    "Pets": [
        metrics("Name", "Breed", "Chip"),
        split("Vet and health", "Care routine", 3),
        register("Date|Weight|Care|Cost", "2242", 6),
        row(4, chart("Weight trend"), pad("Changes to discuss")),
    ],
    "Recipe": [
        row(2, pad("Name", 2), pad("Serves"), pad("Source and rating", 1.5)),
        metrics("Prep", "Cook", "Temperature"),
        row(9, todo("Ingredients and amounts", 1), numbered("Method", 0, 1.35)),
        split("Storage", "Next time", 2),
    ],
    "Want to try": [
        split("Inspiration", "Try this week", 3),
        register("Dish|Source|Category|Try on", "4322", 9, True),
        row(3, pad("Favorites"), pad("Adjust before retrying")),
    ],
    "Meal ideas": [
        row(6, numbered("Breakfast"), numbered("Lunch")),
        row(6, numbered("Dinner"), numbered("Snacks")),
        row(2, pad("Fast fallback"), pad("Use up first")),
    ],
    "Kitchen stock": [
        metrics("Updated", "Pantry", "Freezer"),
        register("Item|Location|Quantity|Use by", "4322", 8),
        row(4, todo("Restock"), pad("Use first"), pad("Freeze")),
    ],
    "Profile": [
        metrics("Name", "Species and breed", "Born"),
        metrics("Color", "Microchip and registration", "Insurance"),
        split("Vet and clinic", "Phone and emergency", 2),
        split("Clinic address", "Allergies and conditions", 3),
        split("Food brand", "Treats", 2),
        ruled("Care instructions", 3),
    ],
    "Pet sitter": [
        split("Carer and dates", "Backup contact", 2),
        row(5, flow("Routine and habits"), pad("Where to find supplies")),
        metrics("Food brand", "Portion", "Treats"),
        row(4, pad("Emergency plan and contacts", 1.5), todo("Handoff")),
    ],
    "Meal prep": [
        metrics("Menu and week", "Budget", "Actual"),
        row(6, flow("Prep order"), todo("Ingredients to use")),
        register("Groceries|Quantity|Cost", "622", 5, True),
        split("Portions", "Store or freeze", 2),
    ],
    "Grocery route": [
        metrics("Store", "Budget", "Spent"),
        row(4, todo("Produce"), todo("Chilled")),
        row(4, todo("Pantry"), todo("Frozen")),
        row(4, todo("Household"), todo("Other stops")),
    ],
    "Medication": [
        metrics("Date", "Medication", "Dose"),
        register("Time|Medication|Dose|Notes", "2323", 6, True),
        register("Symptoms|Time|Severity|Notes", "3223", 5),
        ruled("Questions for next visit", 2),
    ],
    "Sleep and mood": [
        metrics("Week", "Bedtime goal", "Wake goal"),
        row(6, pad("Day|Hours|Mood|Energy", 1, "family")),
        row(5, chart("Hours slept"), pad("Patterns and triggers")),
        ruled("One change to try", 2),
    ],
    "Training": [
        metrics("Date", "Session goal", "Duration"),
        register("Exercise|Sets|Reps|Load|Rest", "42222", 8),
        row(2, scale("Effort"), scale("Recovery")),
        split("Progress", "Next session", 3),
    ],
    "Measurements": [
        metrics("Baseline", "Units", "Check-in"),
        register("Date|Weight|Waist|Hips|Notes", "22223", 6),
        row(6, chart("Progress chart"), pad("Observations", 0.6)),
    ],
    "Self care": [
        row(2, scale("Energy"), scale("Mood")),
        row(5, todo("Morning routine"), todo("Evening routine")),
        split("Needs", "Boundaries", 4),
        split("What helped?", "Support to ask for", 3),
    ],
    "Habits": [
        metrics("Week of", "Anchor habit", "Reward"),
        row(9, checkgrid("Habit")),
        row(3, mark("Streak", 7), pad("What made it easier?")),
    ],
    "Toolkit": [
        row(4, pad("What helps me recharge?"), pad("Early warning signs")),
        row(5, numbered("Small steps for a hard day", 3), pad("People I can call")),
        row(4, flow("My reset routine"), note("A calming reminder")),
    ],
    "Reading": [
        row(2, pad("Title", 2), pad("Author")),
        row(2, mark("Progress"), scale("Rating")),
        split("Key ideas", "Favorite passages and pages", 6),
        row(4, pad("Reflection", 2), todo("Follow-up reading")),
    ],
    "Budget": [
        metrics("Income", "Expenses", "Balance"),
        register("Category|Planned|Actual|Difference", "4222", 7),
        row(3, pad("Fixed costs"), pad("Savings"), pad("Left to spend")),
        split("Adjustments", "Notes", 3),
    ],
    "Recurring bills": [
        split("Billing period", "Review by", 2),
        register("Service|Cost|Cycle|Renewal|Keep?", "32222", 8),
        row(4, todo("Cancel or renegotiate"), pad("Confirmation and savings")),
    ],
    "Bills": [
        metrics("Income", "Bills + savings", "Left to spend"),
        register("Paid / bill|Due date|Amount", "532", 9, True),
        row(3, pad("Adjustments"), todo("Unpaid and carryover")),
    ],
    "Debt payoff": [
        metrics("Debt", "Starting balance", "Target"),
        row(2, mark("Paid off", 10), pad("Rate and minimum")),
        register("Date|Payment|Interest|Remaining", "2333", 7),
        split("Next payment", "Extra principal", 2),
    ],
    "Savings": [
        metrics("Goal", "Target", "Due"),
        row(6, pad("Goal progress   /   shade one box per 5%", 1, "goals")),
        register("Date|Deposit|Saved|Balance", "2333", 7),
        row(3, pad("Remaining"), pad("Next deposit")),
    ],
    "Transactions": [
        metrics("Period", "Opening balance", "Closing balance"),
        register("Date|Category|Amount|Notes", "2324", 10),
        split("Income total", "Expense total", 2),
    ],
    "Inbox": [
        row(2, pad("Capture window"), pad("Next sort")),
        register("Sorted / capture|Moved to|Next step|When", "4332", 11, True),
        split("Still undecided", "Clear by", 2, 2),
    ],
    "Clarify": [
        ruled("Desired outcome", 3),
        row(5, todo("Do now"), todo("Schedule")),
        row(5, todo("Delegate"), pad("File or discard")),
    ],
    "Next actions": [
        split("Context", "Available time", 2, 2),
        register("Action|Context|Priority|Due", "5322", 9, True),
        row(3, numbered("Next three", 3), pad("Blockers")),
    ],
    "Projects": [
        row(3, pad("Active focus"), mark("Capacity", 5)),
        register("Outcome|Next action|Deadline", "442", 8),
        split("Paused", "Ready to close", 3),
    ],
    "Waiting for": [
        split("Review date", "Escalation contact", 2),
        register("Request|Person|Sent|Follow up", "4322", 8),
        row(4, todo("Ping today"), pad("Reply and outcome")),
    ],
    "Someday": [
        row(6, note("Ideas to explore"), pad("Why it matters")),
        register("Idea|Revisit on|First experiment", "424", 5),
        split("Promote to project", "Let go", 3),
    ],
    "Reference": [
        split("Collection", "Last verified", 2, 2),
        register("Topic|Where to find it|Tags", "352", 8),
        row(4, pad("Related sources"), note("Sketch or key")),
    ],
    "Emergency contacts": [
        split("Local emergency number", "Household address", 3),
        row(3, pad("First call"), pad("Backup call")),
        register("Name|Relationship|Phone|Backup", "3332", 8),
    ],
    "Household members": [
        split("Household", "Updated", 2, 2),
        register("Name|Birth date|Contact|Needs", "3233", 8),
        split("Accessibility needs", "Support person", 4),
    ],
    "Meeting places": [
        row(5, note("Primary route"), note("Alternate route")),
        register("Location|Route|Contact", "343", 5),
        split("Check-in time", "If separated", 3),
    ],
    "Medical information": [
        split("Person", "Primary clinician", 2),
        row(4, pad("Allergies"), pad("Conditions")),
        register("Person|Condition|Allergy|Care team", "2333", 6),
        ruled("Care instructions on file", 2),
    ],
    "Medications": [
        metrics("Person", "Prescriber", "Pharmacy"),
        register("Person|Medicine|Directions|Pharmacy", "2343", 8),
        split("Refills", "Contact numbers", 3),
    ],
    "Children and dependents": [
        split("Name", "School or provider", 2),
        split("Pickup contacts", "Care needs", 4),
        register("Dependent|School|Pickup contacts", "334", 5),
        ruled("Backup arrangements", 3),
    ],
    "Pet care": [
        metrics("Pet", "Vet", "Carer"),
        row(5, flow("Daily care"), pad("Needs")),
        split("Supplies", "Where to take them", 4),
        ruled("Backup carer", 2),
    ],
    "Home and utilities": [
        row(5, note("Shutoff map", 1.4), pad("Access notes")),
        register("Service|Shutoff location|Phone", "352", 6),
        split("Building contact", "Last checked", 2),
    ],
    "Insurance": [
        split("Covered person or property", "Agent", 2, 2),
        register("Provider|Coverage|Policy reference|Phone", "2333", 7),
        row(4, todo("Claim checklist"), pad("Claim reference and date")),
    ],
    "Financial contacts": [
        split("Trusted contact", "Phone", 2),
        register("Institution|Contact|Document location", "334", 8),
        ruled("Access arrangements   /   No passwords", 3),
    ],
    "Legal documents": [
        metrics("Custodian", "Contact", "Last updated"),
        register("Document|Location|Contact", "433", 8, True),
        split("Renewals", "Copies held by", 3),
    ],
    "Vehicles": [
        metrics("Vehicle", "Plate", "Roadside service"),
        split("Insurance contact", "Spare keys", 3),
        register("Vehicle|Plate|Roadside service", "334", 5),
        split("Service location", "Emergency kit", 3),
    ],
    "Emergency supplies": [
        metrics("Stored at", "Checked by", "Next review"),
        register("Item|Location|Replace by", "442", 8, True),
        row(4, todo("Restock"), todo("Replace soon")),
    ],
    "Evacuation plan": [
        row(5, note("Exit routes"), pad("Destination and backup")),
        register("Step|Responsible person|Backup", "442", 6, True),
        row(3, todo("Take along"), pad("Check-in contact")),
    ],
    "Health card": [
        metrics("Name", "Born", "Blood type", "Organ donor"),
        split("Doctor and insurance", "Emergency contact", 2),
        split("Conditions and surgeries", "Allergies and medications", 4),
        ruled("If I cannot speak   /   wishes and contact", 3),
        split("Documents", "Care proxy", 2),
    ],
    "First aid kit": [
        metrics("Kit location", "Checked on", "Next check"),
        register("Supply|Quantity|Expires|Restock", "4222", 9, True),
        split("Missing items", "Replaced on", 3),
    ],
    "Final wishes": [
        split("Name", "Review date", 2, 2),
        ruled("Instructions", 5),
        split("Document locations", "People to notify", 4),
        ruled("Additional wishes", 3),
    ],
    "Timeline": [
        metrics("Start", "Finish", "Budget"),
        row(6, pad("Milestones by week", 1, "timeline")),
        register("Milestone|Owner|Deadline", "532", 5),
        split("Dependencies", "Risks", 2),
    ],
    "Actions": [
        row(3, numbered("Critical path", 3), pad("Blocked by")),
        register("Action|Owner|Due", "532", 9, True),
        split("Resolved", "Next handoff", 2),
    ],
    "Delivery": [
        metrics("Project", "Handoff date", "Recipient"),
        register("Deliverable|Approved by|Date", "532", 6, True),
        split("Results", "Lessons", 3),
        row(3, todo("Next steps"), pad("Sign-off")),
    ],
    "Plan": [
        metrics("Income", "Fixed costs", "Savings", "Available"),
        register("Category|Planned|Actual|Difference", "4222", 8),
        row(4, todo("Bills due"), pad("Adjustments")),
    ],
    "Expenses": [
        metrics("Month", "Spending cap", "Available"),
        register("Date|Purchase|Category|Amount", "2432", 10),
        split("Total spent", "Over or under", 2),
    ],
    "Review": [
        metrics("Income", "Outflow", "Difference"),
        row(4, chart("Weekly spending"), pad("What changed?")),
        split("Changes for next month", "Notes", 5),
    ],
    "Kitchen notes": [
        split("Variations and substitutions", "Next time", 5, 1.4),
        row(4, pad("Storage and reheating"), pad("Pairings")),
        row(4, note("Plating"), pad("Tasting notes", 1.5)),
    ],
    "Health": [
        metrics("Pet", "Clinic", "Next visit"),
        register("Date|Vet and reason|Treatment|Return", "2432", 6),
        register("Vaccine|Given|Due", "433", 5),
    ],
    "Care": [
        register("Food|Amount|Time", "433", 4),
        register("Medication|Dose|Schedule", "433", 4),
        register("Date|Grooming|Exercise", "244", 5),
    ],
    "Weight": [
        metrics("Pet", "Units", "Baseline"),
        row(6, chart("Weight trend")),
        register("Date|Weight|Diet|Notes", "2234", 6),
    ],
    "Costs": [
        metrics("Pet", "Budget", "Total"),
        register("Date|Service|Cost|Paid", "2522", 9, True),
        split("Reimbursements", "Remaining budget", 3),
    ],
    "Check-in": [
        row(2, scale("Energy"), scale("Mood")),
        split("Body and energy", "Mind and mood", 4),
        split("Support and connection", "Rest and recovery", 4),
        ruled("What do I need next?", 3),
    ],
    "Routine": [
        row(6, todo("Morning"), todo("Evening")),
        row(5, todo("Weekly reset"), pad("Make it easier")),
        row(2, mark("Days practiced", 7)),
    ],
    "Reflection": [
        split("What helped?", "What drained me?", 5),
        row(4, pad("Boundaries"), note("A memory")),
        row(4, todo("Next month"), pad("Proud of")),
    ],
    "Budget notes": [
        metrics("Period", "Account", "Amount"),
        ruled("Unplanned expenses"),
        register("Adjustment|Due|Amount", "523", 6),
        split("Decisions", "Carry forward"),
    ],
    "Projects notes": [
        metrics("Project", "Phase", "Date"),
        row(8, pad("Observations"), note("Design sketch")),
        register("Change|Owner|Deadline", "522", 5),
    ],
    "Pets notes": [
        metrics("Pet", "Date", "Location"),
        row(6, pad("Behavior"), pad("Food and activity")),
        ruled("Questions for the vet", 4),
        split("Follow-up", "Next visit"),
    ],
    "Undated Meetings notes": [
        metrics("Meeting", "Date", "Attendees"),
        row(7, pad("Discussion", 2), pad("Open questions")),
        ruled("Agreements", 3),
        register("Follow-up|Who|By", "522", 4),
    ],
    "Notes": [
        split("Topic", "Date", 2, 2),
        row(9, pad("Notes", 2), note("Sketch")),
        row(3, todo("Follow-up"), pad("Reference")),
    ],
    "Day notes": [
        row(2, scale("Mood"), pad("Weather"), mark("Water", 8)),
        split("Quote of the day", "Meals and snacks", 3),
        row(9, pad("Extra notes", 2), note("Sketch")),
    ],
    "Tasks": [
        row(2, todo("01   One big task", count=1)),
        row(5, todo("03   Medium tasks", count=3), todo("05   Small tasks", count=5)),
        split("Brain dump", "Waiting on", 3),
        row(3, todo("Tomorrow"), pad("Carry forward")),
    ],
    "Journal": [
        row(2, scale("Mood"), scale("Energy"), pad("Weather")),
        ruled("What happened today?", 7),
        row(4, pad("What I want to remember", 2), note("A detail")),
        ruled("Tomorrow", 2),
    ],
    "Gratitude": [
        row(4, numbered("Morning   /   I appreciate", 3), pad("My intention")),
        ruled("An affirmation", 2),
        row(
            4,
            numbered("Evening   /   Good moments", 3),
            pad("What made them possible?"),
        ),
        ruled("What could make tomorrow better?", 3),
    ],
    "Meals": [
        row(4, pad("Breakfast"), pad("Lunch")),
        row(4, pad("Dinner"), pad("Snacks")),
        row(2, mark("Water", 8), pad("Food spending")),
        row(4, todo("Prep for tomorrow"), pad("Leftovers")),
    ],
    "Goals": [
        row(3, numbered("Monthly goals", 3), pad("What success looks like")),
        row(5, flow("Milestones"), todo("Actions")),
        split("Obstacles", "Support", 3),
        row(2, mark("Progress")),
    ],
    "Follow-ups": [
        metrics("Month", "Next review"),
        register("Meeting|Action|Owner|Due", "2422", 9, True),
        split("Unresolved", "Carry forward", 3),
    ],
    "Food budget": [
        metrics("Target", "Spent", "Balance"),
        row(7, log("Week|Groceries|Dining out|Other", "2332", 6)),
        row(4, chart("Weekly totals"), pad("Adjustments")),
    ],
    "Rolling tasks": [
        row(3, todo("Carried in"), pad("This month")),
        register("Action|Owner or context|Due", "532", 8, True),
        row(3, todo("Carry forward"), pad("Drop or delegate")),
    ],
    "Shopping list": [
        metrics("Budget", "Actual", "Remaining"),
        register("Groceries|Quantity|Cost", "622", 8, True),
        row(4, todo("Meal prep"), pad("Use up first")),
    ],
    "Weekly wellness": [
        split("Week of", "Intention", 2),
        row(7, pad("Day|Mood|Energy|Rest", 1, "family")),
        split("What helped?", "Next week", 4),
    ],
    "Quick capture": [
        row(6, pad("Capture", 2), note("Sketch")),
        register("Next action|Owner|Deadline", "532", 5, True),
        split("File under", "Follow up", 2),
    ],
    "Custom": [
        split("Focus", "Date", 2, 2),
        row(8, pad("Notes", 1.6), note("Ideas")),
        row(4, todo("Next steps"), pad("Follow-up")),
    ],
}
SHEETS["Brief"] = SHEETS["Project plan"]
SHEETS["Recipes"] = SHEETS["Recipe"]
SHEETS["Pet profile"] = SHEETS["Profile"]
SHEETS["Meeting"] = SHEETS["Meeting notebook"]


def worksheet(
    canvas, name, x, y, width, bottom, accent=teal, spacing=32, first=0, color=True
):
    """Cache repeated vector stationery, keeping links on the actual page."""
    cache = canvas.__dict__.setdefault("_sheets", {})
    key = (name, x, y, width, bottom, accent, spacing, first)
    if key in cache:
        canvas.doForm(cache[key])
        return
    ident = "Sheet" + str(len(cache))
    cache[key] = ident
    canvas.beginForm(ident)
    height = canvas._pagesize[1]
    canvas.setStrokeColor(rule)
    canvas.setLineWidth(1.05)

    def stroke(a, b, r, s):
        canvas.line(a, height - b, r, height - s)

    def outline(a, b, w, h):
        canvas.rect(a, height - b - h, w, h)

    def fill(a, b, w, h, color):
        canvas.setFillColor(color)
        canvas.rect(a, height - b - h, w, h, fill=1, stroke=0)

    def write(a, b, t, w, size=11, color=ink, mid=False):
        canvas.setFillColor(color)
        canvas.setFont(bold, min(size, w / max(0.01, stringWidth(t, bold, 1))))
        (canvas.drawCentredString if mid else canvas.drawString)(a, height - b, t)

    def panel(a, b, w, h, part, idx):
        title, _, kind, n = part
        head = 20 if height < 700 else 23
        band = h - head
        assert band > 10, (name, title, band)
        tone = accent
        if color:
            if name in ("Priority matrix", "Tasks") and title[:2].isdigit():
                tone = {
                    "01": RAMP[0],
                    "02": RAMP[4],
                    "03": RAMP[1],
                    "04": "#645787",
                    "05": RAMP[3],
                }[title[:2]]
            elif kind == "cards":
                tone = [RAMP[1], RAMP[4], RAMP[3]][idx]
            elif kind in ("goals", "track", "chart"):
                tone = RAMP[3]
        fill(a, b, w, head, tint(tone, 30) if color else wash)
        fill(a, b, 4, head, tone)
        cols = title.split("|")
        mode, _, ratios = kind.partition(":")
        ratios = list(map(int, ratios)) if ratios else [1] * len(cols)
        if mode == "family":
            ratios = [2, 5, 5, 5]
        if mode == "gift":
            ratios = [5, 2, 2, 2]
        assert len(cols) == len(ratios), (name, cols)
        r = a
        for i, (col, weight) in enumerate(zip(cols, ratios)):
            cw = w * weight / sum(ratios)
            if i:
                stroke(r, b + 3, r, b + h)
            write(r + 7, b + head * 0.7, col.upper(), cw - 10, 10.6)
            r += cw
        t = b + head
        n = n or max(1, round(band / spacing))
        if mode in ("week", "timeline"):
            span = 7 if mode == "week" else 8
            dx = w * 0.61 / span
            start = a + w * 0.39
            for i in range(span):
                write(
                    start + (i + 0.5) * dx,
                    b + head * 0.7,
                    ("MTWTFSS"[(first + i) % 7] if span == 7 else str(i + 1)),
                    dx - 4,
                    10,
                    teal,
                    True,
                )
                stroke(start + i * dx, t, start + i * dx, b + h)
            n = max(n, 6)
        if mode in ("scale", "track"):
            n = 5 if mode == "scale" else n
            step = (w - 8) / n
            for i in range(n):
                px = a + 4 + step * (i + 0.5)
                if mode == "scale":
                    canvas.circle(px, height - t - band / 2, min(9, band * 0.46))
                    write(px, t + band / 2 + 3, str(i + 1), step - 1, 9, ink, True)
                else:
                    side = min(step - 3, band * 0.75, 17)
                    outline(px - side / 2, t + (band - side) / 2, side, side)
                    if color:
                        fill(
                            px - side / 2,
                            t + (band - side) / 2,
                            side,
                            3,
                            RAMP[i * 5 // n],
                        )
            return
        if mode == "goals":
            step = w * 0.68 / 20
            for j in range(6):
                cy = t + band * (j + 0.5) / 6
                write(a + 4, cy + 3, str(j + 1), 14, 9, teal)
                stroke(a + 18, cy + 6, a + w * 0.30, cy + 6)
                for k in range(20):
                    side = min(step - 2, band / 8)
                    if color:
                        fill(
                            a + w * 0.32 + k * step,
                            cy - side / 2,
                            side,
                            3,
                            RAMP[k // 4],
                        )
                    outline(a + w * 0.32 + k * step, cy - side / 2, side, side)
            return
        if mode == "risk":
            for i in range(3):
                for j in range(3):
                    u = a + i * w / 3
                    v = t + j * band / 3
                    if color:
                        fill(u, v, w / 3, band / 3, tint(RAMP[2 + j - i], 30))
                    elif i > j:
                        fill(u, v, w / 3, band / 3, "#F7E5D8")
                    outline(u, v, w / 3, band / 3)
                    write(
                        u + 5,
                        v + 11,
                        ("High", "Med", "Low")[j] + " / " + ("Low", "Med", "High")[i],
                        w / 3 - 9,
                        8,
                    )
            return
        if mode in ("chart", "grid"):
            for i in range(13):
                stroke(a + i * w / 12, t, a + i * w / 12, b + h)
            for i in range(1, 9):
                stroke(a, t + band * i / 8, a + w, t + band * i / 8)
            if mode == "chart":
                canvas.setStrokeColor(ink)
                stroke(a, t, a, b + h)
                stroke(a, b + h, a + w, b + h)
                canvas.setStrokeColor(rule)
            return
        if mode == "family":
            n = 7
        dy = band / n
        for j in range(n):
            top = t + j * dy
            cy = top + dy / 2
            if mode == "cards":
                outline(a, top + 3, w, dy - 4)
                write(a + 5, top + 15, str(j + 1), 20, 9, teal)
                stroke(a + 6, top + dy * 0.7, a + w - 6, top + dy * 0.7)
                continue
            stroke(a, top + dy, a + w, top + dy)
            if mode in ("check", "checked"):
                outline(a + 5, cy - 5, 10, 10)
            if mode == "gift":
                for q in [6, 8, 10]:
                    outline(a + w * q / 11 - 5, cy - 5, 10, 10)
            if mode == "family":
                write(
                    a + 5,
                    cy + 3,
                    ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")[(first + j) % 7],
                    w * 2 / 17 - 8,
                    10,
                    teal,
                )
            if mode == "numbers":
                write(a + 6, cy + 3, f"{j+1:02}", 20, 9, rust)
            if mode == "steps":
                if j:
                    stroke(a + 11, cy - dy + 4, a + 11, cy - 4)
                canvas.circle(a + 11, height - cy, 4)

    rows = SHEETS[name]
    unit = (bottom - y - 10 * (len(rows) - 1)) / sum(h for h, _ in rows)
    for weight, parts in rows:
        step = (width - 12 * (len(parts) - 1)) / sum(part[1] for part in parts)
        a = x
        for j, part in enumerate(parts):
            w = part[1] * step
            panel(a, y, w, weight * unit, part, j)
            a += w + 12
        y += weight * unit + 10
    canvas.endForm()
    canvas.doForm(ident)


def activity(name, top=168, first=0):
    worksheet(c, name, L, top, W, 787, accent=c.hue, first=first)
