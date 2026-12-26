"""Portrait vector stationery. Coordinates measured down from the top edge."""

from pathlib import Path
from reportlab.pdfgen.canvas import Canvas
from reportlab.pdfbase.pdfmetrics import stringWidth

ink, teal, rust, rule, wash = "#152932", "#005954", "#963A17", "#A9B5B7", "#E4EFEB"
bold, serif, regular = "Helvetica-Bold", "Times-Roman", "Helvetica"
L, R, W, H = 48, 600, 552, 864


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
    assert size >= 8, (s, size)
    c.setFillColor(color)
    c.setFont(font, size)
    {"left": c.drawString, "mid": c.drawCentredString, "end": c.drawRightString}[align](
        x, H - y, s
    )


def line(x, y, a, b, color=rule, weight=0.65):
    c.setStrokeColor(color)
    c.setLineWidth(weight)
    c.line(x, H - y, a, H - b)


def box(x, y, w, h, fill=None, edge=None):
    if fill:
        c.setFillColor(fill)
    if edge:
        c.setLineWidth(0.8)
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
        box(a, y, step - 2, 33, teal if key == active else wash)
        text(
            a + step / 2 - 1,
            y + 21,
            label,
            11,
            bold,
            "white" if key == active else ink,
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
    keys.add(key)
    c.bookmarkPage(str(key))
    if len(keys) == 1 or str(key).startswith("m:"):
        c.addOutlineEntry(title, str(key))
    for i, h in enumerate([11, 17, 14]):
        box(L + 6 * i, 40 - h, 4, h, rust if i == 2 else teal)
    text(74, 39, "INKFOLIO    /    " + book.upper(), 11, bold, teal, limit=300)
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
    box(x, y, w, 25, wash)
    for i, label in enumerate(labels):
        text(x + i * step + 7, y + 17, label.upper(), 10.5, bold, teal, limit=step - 12)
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
