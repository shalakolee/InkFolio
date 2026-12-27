"""Refresh just the primary download after the stable release is public."""

import base64
import json
import os
import re
import subprocess


def render(text, repo, release):
    tag = release["tag_name"]
    if not re.fullmatch(r"v[0-9]+[.][0-9]+[.][0-9]+", tag):
        raise ValueError("Unexpected stable tag")
    names = [
        a["name"]
        for a in release["assets"]
        if re.fullmatch(r"InkFolio-[0-9]{4}-Monday[.]pdf", a["name"])
    ]
    name = max(names)
    url = f"https://github.com/{repo}/releases"
    block = (
        "<!-- primary-download -->\n"
        f"**[Download InkFolio {tag} · {name[9:13]} Monday PDF]({url}/download/{tag}/{name})**"
        f" · [All editions]({url}/latest)\n"
        "<!-- /primary-download -->"
    )
    updated, n = re.subn(
        "<!-- primary-download -->.*?<!-- /primary-download -->",
        block,
        text,
        flags=re.S,
    )
    if n != 1:
        raise ValueError("Expected a single download block")
    return updated


if __name__ == "__main__":
    repo = os.environ["GITHUB_REPOSITORY"]
    api = f"repos/{repo}/"

    def read(path):
        return json.loads(subprocess.check_output(["gh", "api", api + path]))

    release = read("releases/latest")
    if release["tag_name"] == os.environ["GITHUB_REF_NAME"]:
        doc = read("contents/README.md")
        original = base64.b64decode(doc["content"]).decode()
        updated = render(original, repo, release)
        if updated != original:
            data = dict(
                sha=doc["sha"],
                message="Refresh primary planner download for " + release["tag_name"],
                content=base64.b64encode(updated.encode()).decode(),
            )
            subprocess.run(
                [
                    "gh",
                    "api",
                    api + "contents/README.md",
                    "--method",
                    "PUT",
                    "--input",
                    "-",
                    "--silent",
                ],
                input=json.dumps(data).encode(),
                check=True,
            )
