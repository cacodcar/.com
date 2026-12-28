"""Render the local Quarto project when its editorial inputs change."""
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess

SOURCE = Path(__file__).resolve().parents[1] / "src"
PROJECT = SOURCE / "inFAQs"
INDEX = SOURCE / "questions.json"


def fingerprint():
    inputs = [PROJECT / "_quarto.yml", *PROJECT.glob("*.qmd"), *(PROJECT / "_includes").rglob("*")]
    digest = sha256()
    for path in sorted(inputs):
        if not path.is_file():
            continue
        digest.update(path.relative_to(PROJECT).as_posix().encode() + b"\0")
        digest.update(path.read_bytes() + b"\0")
    return digest.hexdigest()


def load():
    """Reuse the checked-in Quarto output for an offline Python-only build."""
    return json.loads(INDEX.read_text(encoding="utf-8"))


def prepare():
    current = fingerprint()
    data = load() if INDEX.exists() else {}
    slugs = ["index", *(post["slug"] for post in data.get("published", []))]
    if data.get("source_hash") == current and all(
            (PROJECT / "_rendered" / f"{slug}.html").is_file() for slug in slugs):
        return data
    if not shutil.which("quarto"):
        raise SystemExit("Rendering inFAQs requires Quarto. Install Quarto 1.9.38 and rerun python3 tools/build.py.")
    subprocess.run(["quarto", "render"], cwd=PROJECT, check=True)
    data = json.loads((PROJECT / "_menu.json").read_text(encoding="utf-8"))
    data["source_hash"] = current
    return data


def content(slug):
    page = (PROJECT / "_rendered" / f"{slug}.html").read_text(encoding="utf-8")
    _, start, rest = page.partition("<body>")
    body, end, _ = rest.rpartition("</body>")
    if not start or not end or not body.strip():
        raise ValueError(f"Check Quarto output for {slug}")
    return body.strip()
