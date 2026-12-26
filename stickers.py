"""Generate real pen paths in a v6 reMarkable notebook."""

from io import BytesIO
from math import cos, sin, pi
from uuid import uuid4
import json
from zipfile import ZipFile, ZIP_DEFLATED
from rmscene import (
    CrdtId,
    CrdtSequenceItem,
    SceneLineItemBlock,
    RootTextBlock,
    simple_text_document,
    write_blocks,
    read_tree,
)
from rmscene.scene_items import Line, Point, Pen, PenColor


def polygon(n, radius=70, inner=None):
    return [
        (
            (inner if i % 2 and inner else radius) * sin(2 * pi * i / n),
            -(inner if i % 2 and inner else radius) * cos(2 * pi * i / n),
        )
        for i in range(n + 1)
    ]


def rect(x, y, w, h):
    return [(x, y), (x + w, y), (x + w, y + h), (x, y + h), (x, y)]


def shapes():
    tick = [(-51, 0), (-15, 36), (60, -43)]
    arrow = [[(-90, 0), (90, 0)], [(41, -42), (90, 0), (41, 42)]]
    yield [tick]
    yield [rect(-65, -65, 130, 130), tick]
    yield [polygon(60), tick]
    yield [polygon(10, 80, 36)]
    yield [polygon(16, 80, 42)]
    yield [
        [
            (0, 66),
            (-70, -4),
            (-70, -40),
            (-45, -60),
            (-21, -60),
            (0, -35),
            (21, -60),
            (45, -60),
            (70, -40),
            (70, -4),
            (0, 66),
        ]
    ]
    yield [polygon(60), [(0, -51), (0, 0), (40, 19)]]
    yield [[(-65, 76), (-65, -72), (73, -72), (30, -24), (73, 16), (-65, 16)]]
    yield [
        rect(-68, -57, 136, 114),
        [(-68, -20), (68, -20)],
        [(-35, -74), (-35, -42)],
        [(35, -74), (35, -42)],
    ]
    yield [rect(-80, -50, 160, 100), [(-80, -50), (0, 15), (80, -50)]]
    yield [[(-50, 70), (-50, -70), (50, -70), (50, 70), (0, 25), (-50, 70)]]
    yield [[(-74, 0), (0, -68), (74, 0)], [(-54, -16), (-54, 63), (54, 63), (54, -16)]]
    for i in range(4):
        yield arrow
        arrow = [[(-y, x) for x, y in path] for path in arrow]
    for n in [3, 4, 5, 6, 8, 60]:
        yield [polygon(n)]
    yield [rect(-90, -52, 180, 104)]
    yield [
        [
            (-96, -50),
            (96, -50),
            (96, 50),
            (-18, 50),
            (-60, 84),
            (-60, 50),
            (-96, 50),
            (-96, -50),
        ]
    ]


def sheet(author, color):
    blocks = [
        b for b in simple_text_document("", author) if not isinstance(b, RootTextBlock)
    ]
    last = CrdtId(0, 0)
    for i, paths in enumerate(shapes()):
        for path in paths:
            pts = [
                Point(-480 + 320 * (i % 4) + x, 160 + 268 * (i // 4) + y, 0, 0, 24, 180)
                for x, y in path
            ]
            stroke = Line(color, Pen.FINELINER_2, pts, 1.0, 0.0)
            uid = CrdtId(1, len(blocks) + 100)
            item = CrdtSequenceItem(uid, last, CrdtId(0, 0), 0, stroke)
            blocks.append(SceneLineItemBlock(parent_id=CrdtId(0, 11), item=item))
            last = uid
    buf = BytesIO()
    write_blocks(buf, blocks)
    buf.seek(0)
    assert len(list(read_tree(buf).walk())) == len(blocks) - 7
    return buf.getvalue()


def build():
    doc, author = str(uuid4()), uuid4()
    pages = []
    size = 0

    def stamp(value):
        return dict(timestamp="1:2", value=value)

    with ZipFile("dist/Library/InkFolio Stickers.rmdoc", "w", ZIP_DEFLATED) as z:
        for i, color in enumerate(
            [PenColor.BLACK, PenColor.BLUE, PenColor.RED, PenColor.GREEN]
        ):
            pid = str(uuid4())
            raw = sheet(author, color)
            size += len(raw)
            z.writestr(f"{doc}/{pid}.rm", raw)
            pages.append(
                dict(id=pid, idx=stamp("b" + chr(97 + i)), template=stamp("Blank"))
            )
        content = dict(
            cPages=dict(
                lastOpened=stamp(pages[0]["id"]),
                original=stamp(-1),
                pages=pages,
                uuids=[dict(first=str(author), second=1)],
            ),
            pageCount=len(pages),
            fileType="notebook",
            formatVersion=2,
            orientation="portrait",
            sizeInBytes=str(size),
            tags=[],
            pageTags=[],
            coverPageNumber=-1,
            zoomMode="bestFit",
            textScale=1,
            lineHeight=-1,
            fontName="",
            textAlignment="justify",
            extraMetadata={},
        )
        meta = dict(
            type="DocumentType",
            visibleName="InkFolio Stickers",
            parent="",
            pinned=False,
            lastModified="0",
            lastOpened="0",
            lastOpenedPage=0,
            version=1,
        )
        z.writestr(doc + ".metadata", json.dumps(meta))
        z.writestr(doc + ".content", json.dumps(content))


if __name__ == "__main__":
    build()
