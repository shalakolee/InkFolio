import unittest, tempfile, json, zipfile, hashlib
from pathlib import Path
from unittest.mock import patch
from datetime import date, timedelta
from io import BytesIO
import pymupdf
import folio, studio, sync, verify


class StudioTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        change = patch.object(sync, "ROOT", Path(tmp.name))
        change.start()
        self.addCleanup(change.stop)
        self.client = studio.app.test_client()

    def post(self, url, data):
        r = self.client.post(
            url,
            base_url=studio.URL,
            headers={"Origin": studio.URL, "X-InkFolio": "Studio"},
            json=data,
        )
        self.assertEqual(r.status_code, 200, r.data[:200])
        return r

    def test_paper(self):
        for side, layout in [("Left", "Landscape"), ("Right", "Portrait")]:
            data = dict(
                start="2028-02-27",
                end="2028-03-02",
                orientation=layout,
                hand=side,
                week="Sunday",
                copies=1,
                meetings=6,
                clients=12,
                business="A client",
                personal="Sketches",
                holidays="US",
            )
            events = {"2028-02-29": ["Meeting"] * 26}
            pdf = folio.build(data, events)
            path = sync.ROOT / "dist" / "preview.pdf"
            path.parent.mkdir(exist_ok=True)
            path.write_bytes(pdf)
            verify.check(path)
            with pymupdf.open(path) as doc:
                self.assertIn("February 29", "".join(pg.get_text() for pg in doc))
                for pg in doc:
                    for word in pg.get_text("words"):
                        self.assertTrue(pg.rect.contains(pymupdf.Rect(word[:4])), word)

    def test_color_edition(self):
        import paper

        def fills(page):
            return {
                "#%02X%02X%02X" % tuple(round(255 * v) for v in item["fill"])
                for item in page.get_drawings()
                if item["fill"]
            }

        for hand in ("Right", "Left"):
            with self.subTest(hand=hand), pymupdf.open(
                stream=folio.build(
                    dict(
                        start="2027-01-01",
                        end="2027-01-03",
                        hand=hand,
                        holidays="US",
                        clients=12,
                        copies=1,
                    )
                ),
                filetype="pdf",
            ) as doc:
                self.assertTrue(set(list(paper.COLORS.values())[:9]) <= fills(doc[1]))
                self.assertTrue({"#FFBCC6", "#BCDFFF"} <= fills(doc[3]))
                pages = {title: n - 1 for _, title, n in doc.get_toc()}
                work = pages["Work"]
                self.assertIn("Risk register", doc[work].get_text())
                self.assertTrue(set(paper.RAMP) <= fills(doc[pages["Money"] + 5]))
                for pg in doc:
                    self.assertNotIn("...", pg.get_text(), pg.number)
                    for word in pg.get_text("words"):
                        self.assertGreaterEqual(word[0], paper.GUTTER - 0.1)
                        self.assertLessEqual(
                            word[2], pg.rect.width - paper.GUTTER + 0.1
                        )

    def test_single_modules(self):
        path = sync.ROOT / "dist" / "preview.pdf"
        path.parent.mkdir()
        for module in folio.MODULES:
            with self.subTest(module=module):
                path.write_bytes(
                    folio.build(
                        dict(
                            start="2027-01-01",
                            end="2027-01-01",
                            modules=[module],
                            clients=12,
                            copies=1,
                        )
                    )
                )
                verify.check(path)

    def test_workflows(self):
        import paper

        pages = {}
        bookmark = folio.Canvas.bookmarkPage

        def record(canvas, key, *args, **kwargs):
            pages[key] = canvas.getPageNumber() - 1
            return bookmark(canvas, key, *args, **kwargs)

        day = date(2027, 1, 3)
        with patch.object(folio.Canvas, "bookmarkPage", record):
            raw = folio.build(
                dict(start="2027-01-02", end="2027-01-04", week="Sunday", copies=2)
            )
        with pymupdf.open(stream=raw, filetype="pdf") as doc:
            refs = {doc.page_xref(i): i for i in range(len(doc))}

            def targets(key):
                return {
                    refs[int(doc.xref_get_key(ref, "Dest")[1][1:].split()[0])]
                    for ref, _, _ in doc[pages[str(key)]].annot_xrefs()
                }

            special = {"Mind map", "Year in pixels", "Wheel of life", *folio.REFERENCES}
            finder = set()
            for key in pages:
                if key == "finder" or key.startswith("('finder',"):
                    finder.update(targets(key))
            for group, items in folio.GROUPS.items():
                for title in items:
                    self.assertIn(title, special | paper.SHEETS.keys())
                    first = (
                        ("directory", 0)
                        if (group, title) == ("Work", "Clients")
                        else (group, title, 1)
                    )
                    self.assertIn(pages[str(first)], finder)
                    links = targets((group, title, 2))
                    self.assertIn(pages["finder"], links)
                    for dest in folio.related(folio.GROUPS, group, title, 2)[:4]:
                        self.assertIn(pages[str(dest)], links)
            for i in range(1, 101):
                profile = ("Work", "Clients", i)
                directory = ("directory", (i - 1) // 10)
                self.assertIn(pages[str(profile)], targets(directory))
                self.assertIn(pages[str(directory)], targets(profile))
                for title in (
                    "Project meetings",
                    "Decisions",
                    "Action index",
                    "Project plan",
                    "Meeting notebook",
                ):
                    view = ("Work", title, i)
                    self.assertIn(pages[str(view)], targets(profile))
                    self.assertIn(pages[str(profile)], targets(view))
            for src, dest in [
                ((day, "Meals"), ("menu", day)),
                (("menu", day), (day, "Meals")),
                (("menu", day), ("shop", day)),
                ((day, "Plan"), ("capture", day)),
                (("Work", "Project plan", 2), ("Library", "Timeline", 2)),
                (("Work", "Project plan", 2), ("Work", "Risk register", 2)),
            ]:
                self.assertIn(pages[str(dest)], targets(src))

    def test_directory_capacity(self):
        cfg = dict(
            start="2027-01-01",
            end="2027-01-01",
            modules=["Work"],
            orientation="Landscape",
            hand="Left",
            copies=12,
        )
        with self.assertRaises(ValueError):
            folio.build(dict(cfg, clients=201))
        path = sync.ROOT / "dist" / "clients.pdf"
        path.parent.mkdir()
        path.write_bytes(folio.build(dict(cfg, clients=200)))
        verify.check(path)
        with pymupdf.open(path) as doc:
            self.assertIn("Client 200", doc[-3].get_text())

    def test_primary_download(self):
        import runpy

        script = Path(__file__).parent / ".github/scripts/update_download.py"
        if not script.exists():
            self.skipTest("Release automation lives in the source repository")
        render = runpy.run_path(str(script))["render"]
        md = (script.parents[2] / "README.md").read_text(encoding="utf8")
        release = dict(
            tag_name="v4.2.8",
            assets=[
                dict(name="InkFolio-2029-Monday.pdf"),
                dict(name="InkFolio-2029-Monday-Left.pdf"),
            ],
        )
        updated = render(md, "owner/planner", release)
        self.assertIn(
            "releases/download/v4.2.8/InkFolio-2029-Monday.pdf", updated.splitlines()[3]
        )
        self.assertEqual(updated, render(updated, "owner/planner", release))

    def test_organizer(self):
        self.assertEqual(
            self.client.post(
                "/action/settings", base_url=studio.URL, json={}
            ).status_code,
            403,
        )
        self.assertEqual(self.client.get("/", base_url=studio.URL).status_code, 200)
        today = date.today()
        task = dict(title="Call", date="2025-01-01", time="09:00", repeat="Weekly")
        t = self.post("/action/task", task).json["tasks"][0]
        self.assertEqual(t["date"], str(today))
        n = self.post("/action/done", t).json["tasks"][0]
        self.assertEqual(n["date"], str(today + timedelta(days=7)))
        for amount in ["10.24", "-5.13"]:
            s = self.post(
                "/action/entry", dict(task, amount=amount, date=str(today))
            ).json
        self.assertEqual(s["balance"], "5.11")
        cfg = dict(folio.DEFAULTS, start=str(today), end=str(today), modules=["Plan"])
        self.post("/action/settings", cfg)
        self.assertEqual(self.post("/preview", dict(cfg, page=8)).mimetype, "image/png")
        with pymupdf.open(stream=self.post("/planner", {}).data, filetype="pdf") as pdf:
            self.assertTrue(
                any(
                    "10.24" in pg.get_text() and "Agenda" in pg.get_text() for pg in pdf
                )
            )

    def test_calendar(self):
        raw = b"BEGIN:VCALENDAR\r\nVERSION:2.0\r\nBEGIN:VEVENT\r\nUID:test\r\nDTSTART;VALUE=DATE:20270101\r\nDTEND;VALUE=DATE:20270102\r\nRRULE:FREQ=DAILY;COUNT=3\r\nSUMMARY:Sample\r\nEND:VEVENT\r\nEND:VCALENDAR\r\n"
        self.assertEqual(
            len(sync.calendar_events(raw, date(2027, 1, 1), date(2027, 1, 3))), 3
        )

    def test_update(self):
        buf = BytesIO()
        with zipfile.ZipFile(buf, "w") as z:
            z.writestr("InkFolio Test.pdf", b"%PDF")
            z.writestr("Studio/script.py", b"ignored")
        raw = buf.getvalue()
        meta = dict(tag_name="v2.0.0", assets=[dict(name="InkFolio.zip", digest="bad")])
        state = sync.read()
        with patch.object(sync, "net", side_effect=[json.dumps(meta), raw]):
            with self.assertRaises(ValueError):
                sync.update(state)
        meta["assets"][0]["digest"] = "sha256:" + hashlib.sha256(raw).hexdigest()
        with patch.object(
            sync, "net", side_effect=[json.dumps(meta), raw, json.dumps(meta)]
        ):
            sync.update(state)
            sync.update(state)
        self.assertEqual(sync.catalog(state), ["InkFolio Test.pdf"])
        self.assertFalse((sync.ROOT / "v2.0.0" / "Studio").exists())
        state["usb"] = sync.catalog(state)
        with patch.object(sync, "device", side_effect=[b"[]", b"ok", b"[]"]) as dev:
            sync.transfer(state)
            sync.transfer(state)
            self.assertEqual(dev.call_count, 3)
            self.assertIn(b"InkFolio Test v2.0.0.pdf", dev.call_args_list[1].args[1])

    def test_backup(self):
        uid = str(sync.uuid.uuid4())
        docs = json.dumps([dict(ID=uid, VissibleName="InkFolio Test", Version=1)])
        buf = BytesIO()
        with zipfile.ZipFile(buf, "w") as z:
            z.writestr("page.rm", b"ink")
        with patch.object(sync, "device", side_effect=[docs, buf.getvalue(), docs]):
            for i in range(2):
                sync.transfer(dict(sync.read(), backup=True))
        self.assertEqual(len(list(sync.ROOT.rglob("*.rmdoc"))), 1)

    def test_launcher(self):
        import launch

        tag = "v2.5.0"
        folder = sync.ROOT / tag
        folder.mkdir()
        archive = folder / "InkFolio.zip"
        with zipfile.ZipFile(archive, "w") as z:
            for name in launch.FILES:
                z.write(launch.BASE / name, "Studio/" + name)
        digest = "sha256:" + hashlib.sha256(archive.read_bytes()).hexdigest()
        meta = dict(
            tag_name=tag,
            draft=False,
            prerelease=False,
            assets=[dict(name="InkFolio.zip", digest=digest)],
        )
        staged = sync.ROOT / "new"
        staged.mkdir()
        with patch.object(sync, "net", return_value=json.dumps(meta)):
            self.assertEqual(launch.select_app(tag, staged), staged)
            archive.write_bytes(b"bad")
            with self.assertRaises(ValueError):
                launch.select_app(tag, staged)

    def test_reminder(self):
        s = sync.read()
        s.update(
            notifications="t" * 32,
            tasks=[dict(title="private", date="2020-01-01", time="09:00", done=False)],
        )
        with patch.object(sync, "net") as send:
            sync.notify(s)
            sync.notify(s)
            self.assertEqual(send.call_count, 1)
            self.assertNotIn(b"private", send.call_args.args[-1])

    def test_notes(self):
        data = folio.build(dict(start="2027-01-01", end="2027-01-01", modules=["Plan"]))
        with patch.object(studio, "build_opener") as opener:
            opener.return_value.open.return_value = BytesIO(b'{"response":"Summary"}')
            response = self.client.post(
                "/notes",
                base_url=studio.URL,
                headers={"Origin": studio.URL, "X-InkFolio": "Studio"},
                data={
                    "file": (BytesIO(data), "page.pdf"),
                    "model": "gemma3:4b",
                    "page": "1",
                },
            )
            self.assertEqual(response.json, dict(text="Summary"))
