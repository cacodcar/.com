"""Import one approved upstream revision. No discovery, scheduling or deployment."""
import argparse
from datetime import date
import json
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
from urllib.parse import quote
from urllib.request import urlopen

if __package__:
    from . import build, publications as pub
else:
    import build
    import publications as pub

REPO = "https://github.com/cacodcar/cacodcar.github.io"
FILE = "bibliography/publications.bib"


def fetch(revision):
    with TemporaryDirectory() as folder:
        def git(*args):
            return subprocess.check_output(["git", *args], cwd=folder)
        git("init", "-q")
        git("fetch", "-q", "--depth=1", "--no-tags", REPO + ".git", revision)
        return git("show", revision + ":" + FILE)


def online(doi):
    url = "https://api.crossref.org/works/" + quote(doi, safe="/")
    with urlopen(url, timeout=20) as response:
        record = json.load(response)["message"]
    if record["DOI"].lower() != doi.lower():
        raise ValueError(f"Crossref DOI mismatch for {doi}")
    parts = record.get("published-online", {}).get("date-parts", [])
    if len(parts) != 1 or len(parts[0]) != 3:
        raise ValueError(f"Review missing or conflicting first-online date for {doi}")
    return date(*parts[0]).isoformat()


def resolve(old, dates, entries, reviewed):
    articles = {k: p for k, p in entries.items() if p["kind"] == "article"}
    if reviewed.keys() - articles.keys():
        raise ValueError("Unknown reviewed article key")
    result = {}
    for key, paper in articles.items():
        previous = old.get(key, {})
        unchanged = previous.get("kind") == "article" and previous.get("doi") == paper.get("doi")
        if key in reviewed:
            result[key] = date.fromisoformat(reviewed[key]).isoformat()
        elif unchanged and key in dates:
            result[key] = dates[key]
        elif not unchanged:
            result[key] = online(paper["doi"])
    # An older undated record can become a candidate after removals.
    for key, paper in sorted(articles.items(), key=lambda pair: pair[1]["year"], reverse=True):
        if key in result:
            continue
        ranked = sorted(result.values(), reverse=True)
        if len(ranked) < 4 or int(paper["year"]) >= date.fromisoformat(ranked[3]).year:
            result[key] = online(paper["doi"])
    return result


def report(old, dates, entries, updated):
    for label, keys in [("Added", entries.keys() - old.keys()),
                        ("Removed", old.keys() - entries.keys()),
                        ("Changed", {k for k in entries.keys() & old.keys() if entries[k] != old[k]})]:
        print(label, sorted(keys))
    for key in sorted(old.keys() | entries.keys()):
        for field in ("doi", "url", *pub.LINKS):
            before, after = old.get(key, {}).get(field), entries.get(key, {}).get(field)
            if before != after:
                print(key, field, before, "->", after)
        if dates.get(key) != updated.get(key):
            print(key, "online", dates.get(key), "->", updated.get(key))
    for label, data, values in [("Previous", old, dates), ("Selected", entries, updated)]:
        print(label, [key for key, _ in pub.recent(data, values)])


def replace(files):
    with TemporaryDirectory(dir=pub.DATA) as folder:
        originals = {}
        for name, data in files.items():
            originals[name] = (pub.DATA / name).read_bytes()
            (Path(folder) / name).write_bytes(data)
        replaced = []
        try:
            for name in files:
                (Path(folder) / name).replace(pub.DATA / name)
                replaced.append(name)
        except BaseException:
            for name in replaced:
                (pub.DATA / name).write_bytes(originals[name])
            raise


def refresh(revision, expected, reviewed, dry_run):
    if not all(re.fullmatch("[0-9a-f]{40}", value) for value in (revision, expected)):
        raise ValueError("Provide the full reviewed commit and Git blob IDs")
    old, dates = pub.snapshot()
    blob = fetch(revision)
    if pub.identity(blob) != expected:
        raise ValueError("Unexpected upstream Git blob")
    entries = pub.records(blob)
    updated = resolve(old, dates, entries, reviewed)
    build.pages((entries, updated))
    report(old, dates, entries, updated)
    edition = {"source": f"{REPO}/blob/{revision}/{FILE}", "blob": expected, "article_dates": updated}
    if not dry_run:
        replace({"publications.bib": blob, "edition.json": (json.dumps(edition, indent=2)+"\n").encode()})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("commit")
    parser.add_argument("blob")
    parser.add_argument("--dates", type=Path, help="Reviewed JSON mapping of keys to ISO publisher dates")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    overrides = json.loads(args.dates.read_text()) if args.dates else {}
    refresh(args.commit, args.blob, overrides, args.dry_run)
