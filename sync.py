"""Local storage, verified GitHub downloads and optional USB transfer."""

import hashlib, json, os, re, subprocess, tempfile, zipfile, uuid
from pathlib import Path
from datetime import datetime, date, timedelta
from urllib.request import build_opener, ProxyHandler, Request, HTTPRedirectHandler
from urllib.parse import urlparse
from threading import RLock
from decimal import Decimal
from icalendar import Calendar
import recurring_ical_events
from tzlocal import get_localzone

ROOT = Path(os.environ.get("LOCALAPPDATA", Path.home() / ".local/share")) / "InkFolio"
ROOT.mkdir(parents=True, exist_ok=True)
LOCK = RLock()
REPO = "shalakolee/InkFolio"
USB = "http://10.11.99.1"
DEFAULT = {
    "settings": {},
    "tasks": [],
    "ledger": [],
    "feeds": {},
    "events": {},
    "notifications": "",
    "usb": [],
    "backup": False,
    "sent": [],
}


def read():
    path = ROOT / "state.json"
    return (
        DEFAULT | json.loads(path.read_text("utf-8"))
        if path.exists()
        else json.loads(json.dumps(DEFAULT))
    )


def save(data):
    file = ROOT / "state.tmp"
    file.write_text(json.dumps(data, indent=2), "utf-8")
    file.replace(ROOT / "state.json")


def net(url, limit, post=None):
    if urlparse(url).scheme != "https":
        raise ValueError("HTTPS required")
    curl = (
        str(Path(os.environ["SystemRoot"]) / "System32/curl.exe")
        if os.name == "nt"
        else "curl"
    )
    cmd = [
        curl,
        "-q",
        "--proto",
        "=https",
        "-fsSL",
        "--max-time",
        "100",
        "--max-filesize",
        str(limit),
        "--user-agent",
        "InkFolio/2",
    ]
    if post:
        cmd += ["--data-binary", "@-"]
    proc = subprocess.run(
        cmd + ["--url", url],
        capture_output=True,
        input=post,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
    if proc.returncode or len(proc.stdout) > limit:
        raise ValueError("HTTPS request failed. Check the connection and URL.")
    return proc.stdout


def version(tag):
    if not re.fullmatch(r"v\d+\.\d+\.\d+", tag):
        raise ValueError("Unexpected release version")
    return tuple(map(int, tag[1:].split(".")))


def update(state):
    release = json.loads(
        net("https://api.github.com/repos/" + REPO + "/releases/latest", 2_000_000)
    )
    tag = release["tag_name"]
    if release.get("prerelease") or release.get("draft"):
        return
    if version(tag) < version(state.get("version", "v0.0.0")):
        return
    target = ROOT / tag
    asset = next(a for a in release["assets"] if a["name"] == "InkFolio.zip")
    if target.exists():
        if (target / "digest").read_text() != asset["digest"]:
            raise ValueError("Release changed. Retained existing files.")
    else:
        raw = net(
            f"https://github.com/{REPO}/releases/download/{tag}/InkFolio.zip",
            180_000_000,
        )
        digest = "sha256:" + hashlib.sha256(raw).hexdigest()
        if digest != asset["digest"]:
            raise ValueError("Release checksum mismatch")
        from io import BytesIO

        with zipfile.ZipFile(BytesIO(raw)) as z, tempfile.TemporaryDirectory(
            dir=ROOT
        ) as tmp:
            folder = Path(tmp) / "verified"
            folder.mkdir()
            if sum(f.file_size for f in z.infolist()) > 600_000_000:
                raise ValueError("Archive too large")
            for name in z.namelist():
                if not name.endswith((".pdf", ".rmdoc")):
                    continue
                if not re.fullmatch(r"[\w -]+(?:/[\w -]+)?\.(pdf|rmdoc)", name):
                    raise ValueError("Invalid file name")
                path = folder / name
                path.parent.mkdir(exist_ok=True)
                path.write_bytes(z.read(name))
            if not list(folder.rglob("*.pdf")):
                raise ValueError("Missing planner files")
            if "Studio/studio.py" in z.namelist():
                (folder / "InkFolio.zip").write_bytes(raw)
            (folder / "digest").write_text(digest)
            folder.rename(target)
    state["version"] = tag


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def device(path, data=None, headers=None):
    request = Request(
        USB + path,
        data=data,
        headers={"Origin": USB, "Referer": USB + "/", **(headers or {})},
    )
    with build_opener(ProxyHandler({}), NoRedirect()).open(
        request, timeout=60 if data or "download" in path else 3
    ) as r:
        return r.read(160_000_001)


def catalog(state):
    if not state.get("version"):
        return []
    root = ROOT / state["version"]
    return sorted(f.relative_to(root).as_posix() for f in root.rglob("*.pdf"))


def transfer(state):
    if not (state["usb"] or state["backup"]):
        return
    docs = json.loads(device("/documents/"))
    if not isinstance(docs, list):
        raise ValueError("Unexpected tablet response")

    def name(d):
        return d.get("VissibleName") or d.get("VisibleName") or d.get("visibleName", "")

    names = {name(d) for d in docs}
    if state["backup"]:
        stack = list(docs)
        seen = set()
        while stack:
            doc = stack.pop()
            uid = str(uuid.UUID(doc["ID"]))
            if uid in seen:
                continue
            seen.add(uid)
            if doc.get("Type") == "CollectionType":
                stack += json.loads(device("/documents/" + uid))
                continue
            if not name(doc).startswith("InkFolio"):
                continue
            key = hashlib.sha256(
                str(
                    doc.get("Version", doc.get("ModifiedClient", datetime.now().date()))
                ).encode()
            ).hexdigest()[:16]
            folder = ROOT / "Backups" / uid
            folder.mkdir(parents=True, exist_ok=True)
            path = folder / (key + ".rmdoc")
            if path.exists():
                continue
            raw = device("/download/" + uid + "/rmdoc")
            if len(raw) > 160_000_000:
                raise ValueError("Backup exceeds size limit")
            from io import BytesIO

            with zipfile.ZipFile(BytesIO(raw)) as z:
                if z.testzip():
                    raise ValueError("Invalid backup")
            path.with_suffix(".tmp").write_bytes(raw)
            path.with_suffix(".tmp").replace(path)
            (folder / "title.txt").write_text(name(doc), "utf-8")
    for file in state["usb"]:
        if file not in catalog(state):
            continue
        title = (
            "InkFolio "
            + Path(file).stem.removeprefix("InkFolio ")
            + " "
            + state["version"]
        )
        if title in state["sent"] or title in names or title + ".pdf" in names:
            continue
        payload = (ROOT / state["version"] / file).read_bytes()
        boundary = uuid.uuid4().hex
        header = f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="{title}.pdf"\r\nContent-Type: application/pdf\r\n\r\n'
        device(
            "/upload",
            header.encode() + payload + f"\r\n--{boundary}--\r\n".encode(),
            {"Content-Type": "multipart/form-data; boundary=" + boundary},
        )
        state["sent"].append(title)
        save(state)


def calendar_events(raw, begin, end):
    result = {}
    zone = get_localzone()
    for item in recurring_ical_events.of(Calendar.from_ical(raw)).between(
        begin, end + timedelta(days=1)
    ):
        value = item.decoded("DTSTART")
        stop = item.decoded("DTEND", value)
        if isinstance(value, datetime):
            value = value.astimezone(zone)
            stamp = value.strftime("%H:%M ")
            start = value.date()
            last = (
                (stop.astimezone(zone) - timedelta(seconds=1)).date()
                if isinstance(stop, datetime)
                else start
            )
        else:
            start = value
            last = stop - timedelta(days=1)
            stamp = "All day "
        d = max(start, begin)
        while d <= min(max(last, start), end):
            result.setdefault(str(d), []).append(
                (stamp if d == start else "Continues ")
                + str(item.get("SUMMARY", "Busy"))
            )
            d += timedelta(days=1)
    return result


def refresh(state):
    from folio import DEFAULTS

    cfg = DEFAULTS | state["settings"]
    begin, end = [date.fromisoformat(cfg[k]) for k in ["start", "end"]]
    if not 0 <= (end - begin).days <= 731:
        raise ValueError("Select up to two years.")
    for key, url in state["feeds"].items():
        if url:
            host = urlparse(url).hostname or ""
            if not any(
                host == s or host.endswith("." + s)
                for s in (
                    "google.com",
                    "outlook.com",
                    "office365.com",
                    "office.com",
                    "live.com",
                )
            ):
                raise ValueError("Use Google or Outlook ICS links.")
            state["events"][key] = calendar_events(net(url, 10_000_000), begin, end)
        else:
            state["events"].pop(key, None)


def rollover(state, today):
    for t in state["tasks"]:
        if not t["done"] and t["date"] < str(today):
            t["date"] = str(today)


def complete(t):
    interval = {"Daily": 1, "Weekly": 7, "Once": 0}[t["repeat"]]
    if interval:
        t["date"] = str(
            max(date.fromisoformat(t["date"]), date.today()) + timedelta(days=interval)
        )
        t.pop("notified", None)
    else:
        t["done"] = not t["done"]


def agenda(state):
    result = {}
    for source in state["events"].values():
        for d, entries in source.items():
            result.setdefault(d, []).extend(entries)
    for t in state["tasks"]:
        if not t["done"]:
            result.setdefault(t["date"], []).append(t["time"] + "   [ ] " + t["title"])
    for entry in state["ledger"]:
        result.setdefault(entry["date"], []).append(
            entry["title"] + "   " + entry["amount"]
        )
    return {k: sorted(v) for k, v in result.items()}


def balance(state):
    return str(sum((Decimal(e["amount"]) for e in state["ledger"]), Decimal("0.00")))


def notify(state):
    topic = state["notifications"]
    if not topic:
        return
    if not re.fullmatch(r"[a-zA-Z0-9_-]{24,64}", topic):
        raise ValueError("Use a private random topic of 24-64 characters.")
    for t in state["tasks"]:
        if (
            not t["done"]
            and not t.get("notified")
            and t["date"] + "T" + t["time"] <= datetime.now().isoformat()
        ):
            net(
                "https://ntfy.sh/" + topic,
                10000,
                b"An InkFolio task is due. Open Studio to review.",
            )
            t["notified"] = True
            save(state)


def run(force=False):
    with LOCK:
        state = read()
        now = datetime.now()
        rollover(state, now.date())
        jobs = [
            ("Updates", update, 3600),
            ("Calendar", refresh, 1800),
            ("USB", transfer, 300),
            ("Reminders", notify, 60),
        ]
        for key, fn, seconds in jobs:
            if not force and now.timestamp() - state.get(key + "Time", 0) < seconds:
                continue
            try:
                fn(state)
                state[key] = "OK"
            except Exception as e:
                state[key] = (
                    "Waiting for tablet"
                    if key == "USB" and isinstance(e, OSError)
                    else str(e) if type(e) == ValueError else type(e).__name__
                )
            state[key + "Time"] = now.timestamp()
            save(state)
        return state
