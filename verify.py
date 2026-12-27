"""Check actual PDF destinations, including the year index in both week modes."""

import calendar
from datetime import date
from pathlib import Path
import pymupdf as pdf
import dated
from paper import GUTTER


def check(path):
    with pdf.open(path) as doc:
        graph = []
        refs = {doc.page_xref(i): i for i in range(len(doc))}
        for page in doc:
            assert page.rect in (pdf.Rect(0, 0, 648, 864), pdf.Rect(0, 0, 864, 648))
            safe = pdf.Rect(
                GUTTER - 0.1, 0, page.rect.width - GUTTER + 0.1, page.rect.height
            )
            for kind, bounds in page.get_bboxlog():
                if kind == "fill-text":
                    assert bounds[0] >= safe.x0 - 2 and bounds[2] <= safe.x1 + 2, (
                        path,
                        page.number + 1,
                        bounds,
                    )
            targets = []

            for ref, _, _ in page.annot_xrefs():
                dest = doc.xref_get_key(ref, "Dest")[1]
                rect = doc.xref_get_key(ref, "Rect")[1]
                assert safe.contains(
                    pdf.Rect(list(map(float, rect.strip("[]").split())))
                ), (path, page.number + 1, rect)
                targets.append(refs[int(dest[1:].split()[0])])
            graph.append(targets)
        seen, stack = set(), [0]
        while stack:
            i = stack.pop()
            if i not in seen:
                seen.add(i)
                stack.extend(graph[i])
        assert len(seen) == len(doc), (path, len(seen), len(doc))
        if path.parent.name not in ("Library", "dist"):
            year, first = path.parent.name.split()
            year = int(year)
            book = path.stem.removesuffix(" " + path.parent.name)
            count = len(dated.books[book])
            days = 365 + calendar.isleap(year)
            base = len(doc) - count * days
            expected = list(range(base, len(doc), count))
            assert [i for i in graph[0] if i >= base] == expected, path
            for n, i in enumerate(expected):
                d = date(year, 1, 1) + dated.DAY * n
                assert f"{d:%A, %B} {d.day}" in doc[i].get_text()
                assert set(range(i, i + count)) <= set(graph[i])
                assert (
                    i
                    in graph[1 + (d.month - 1) * (3 if book == "Daily Journal" else 2)]
                )
                offset = (
                    date(year, 1, 1).weekday() - (0 if first == "Monday" else 6)
                ) % 7
                assert (
                    i
                    in graph[
                        (
                            1
                            + (36 if book == "Daily Journal" else 24)
                            + (offset + n) // 7
                            if book != "Meals"
                            else 25 + 2 * ((offset + n) // 7)
                        )
                    ]
                )
        if path.name.startswith("InkFolio 2027"):
            # The year view links to the month headers and the first page of each day.
            destinations = [n for n in graph[2] if 2 < n < doc.get_toc()[2][2] - 1]
            assert len(destinations) == 365 + 12
            months = sorted(destinations)[:12]
            assert len(months) == 12
            daily = [n for n in destinations if n not in months]
            for offset, n in enumerate(daily):
                d = date(2027, 1, 1) + offset * dated.DAY
                assert f"{d:%A, %B} {d.day}, 2027" in doc[n].get_text()
                assert n in graph[months[d.month - 1]]
                for page in range(n, n + 11):
                    assert set(months).issubset(graph[page])
                    assert set(range(n, n + 11)).issubset(graph[page])
            assert "Today's win".upper() in doc[daily[0]].get_text()
            assert "M5" in doc[daily[-1]].get_text()
            sections = {title: num - 1 for _, title, num in doc.get_toc()}
            assert "CPR basics" in doc[sections["Emergency"]].get_text()
            assert "Finder" in doc[sections["Work"]].get_text()
            assert "Activity finder" in doc[-1].get_text()
        return len(doc), sum(map(len, graph))


if __name__ == "__main__":
    files = sorted(Path("dist").glob("*/*.pdf"))
    assert len(list(Path("dist/Library").glob("*.pdf"))) == 8
    assert len(files) > 8
    for folder in {f.parent for f in files if f.parent.name != "Library"}:
        assert len(list(folder.glob("*.pdf"))) == 7
    files += list(Path("dist").glob("InkFolio *.pdf"))
    from concurrent.futures import ProcessPoolExecutor

    with ProcessPoolExecutor(max_workers=3) as pool:
        totals = list(
            pool.map(check, sorted(files, key=lambda path: -path.stat().st_size))
        )
    print(
        len(files),
        "PDFs,",
        sum(t[0] for t in totals),
        "pages,",
        sum(t[1] for t in totals),
        "links",
    )
