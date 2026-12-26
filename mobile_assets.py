"""Expose the exact verified PDFs as standalone mobile downloads."""

from pathlib import Path
from zipfile import ZipFile
import re


def publishable_files(archive, output):
    output.mkdir(exist_ok=True, parents=True)
    names = set()
    with ZipFile(archive) as bundle:
        for item in bundle.infolist():
            if not item.filename.endswith(".pdf"):
                continue
            name = Path(item.filename).name.replace(" ", "-")
            if not re.fullmatch(r"[A-Za-z0-9-]+\.pdf", name) or name in names:
                raise ValueError(item.filename)
            names.add(name)
            (output / name).write_bytes(bundle.read(item))
    for start in ("Monday", "Sunday", "Monday-Left", "Sunday-Left"):
        if f"InkFolio-2027-{start}.pdf" not in names:
            raise ValueError(f"Missing {start} edition")
    return sorted(names)


if __name__ == "__main__":
    print(len(publishable_files(Path("InkFolio.zip"), Path("mobile"))), "mobile PDFs")
