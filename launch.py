"""Start the bundled Studio or the newest verified compatible GitHub edition."""

import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile
import sync

BASE = Path(__file__).resolve().parent
APP_VERSION = "v2.1.0"
FILES = (
    "studio.py",
    "sync.py",
    "folio.py",
    "notebooks.py",
    "dated.py",
    "paper.py",
    "templates/studio.html",
    "requirements.txt",
    "launch.py",
)


def select_app(tag, folder):
    if sync.version(tag) <= sync.version(APP_VERSION):
        return BASE
    archive = sync.ROOT / tag / "InkFolio.zip"
    if not archive.exists():
        return BASE
    raw = archive.read_bytes()
    release = json.loads(
        sync.net(
            f"https://api.github.com/repos/{sync.REPO}/releases/tags/{tag}", 2_000_000
        )
    )
    if release["tag_name"] != tag or release["draft"] or release["prerelease"]:
        return BASE
    asset = next(a for a in release["assets"] if a["name"] == "InkFolio.zip")
    if asset["digest"] != "sha256:" + hashlib.sha256(raw).hexdigest():
        raise ValueError("Checksum mismatch")
    from io import BytesIO

    with zipfile.ZipFile(BytesIO(raw)) as z:
        for file in FILES:
            out = folder / file
            out.parent.mkdir(exist_ok=True)
            out.write_bytes(z.read("Studio/" + file))
    if (folder / "requirements.txt").read_text().strip() != (
        BASE / "requirements.txt"
    ).read_text().strip():
        print("Dependencies changed. Open the new release separately to install them.")
        return BASE
    print("Opening verified Studio", tag)
    return folder


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as temp:
        try:
            app = select_app(sync.read().get("version", APP_VERSION), Path(temp))
        except Exception:
            print("Update unavailable. Using the bundled edition.")
            app = BASE
        sys.exit(subprocess.call([sys.executable, str(app / "studio.py")], cwd=app))
