"""Read the reviewed single-line-field BibTeX export and format shared citations."""
from datetime import date
from hashlib import sha1
from html import escape
import json
from pathlib import Path
import re

DATA = Path(__file__).resolve().parents[1] / "src/bibliography"


def records(blob):
    """Fail on unexpected exporter syntax instead of silently losing records."""
    entries = {}
    for block in re.split(r"\n\s*\n", blob.decode("utf-8").strip()):
        header, *fields, end = block.splitlines()
        match = re.fullmatch(r"@(\w+)\{([\w-]+),", header)
        if not match or end != "}":
            raise ValueError(f"Unexpected bibliography record near {header}")
        kind, key = match.groups()
        if key in entries:
            raise ValueError(f"Duplicate citation key {key}")
        entry = {"kind": kind, "raw": block}
        for line in fields:
            field = re.fullmatch(r"  (\w+) = \{(.+)\},?", line)
            if not field or field[1] in entry:
                raise ValueError(f"Unexpected or duplicate field in {key}")
            entry[field[1]] = field[2]
        entries[key] = entry
    return entries


def recent(entries, dates):
    """Include journal articles only. A new tie needs a reviewed publication date."""
    articles = {k: v for k, v in entries.items() if v["kind"] == "article"}
    if len(articles) < 4 or dates.keys() - articles.keys():
        raise ValueError("Check the publication list and article dates")
    if len(dates) < 4:
        raise ValueError("Review first publication dates")
    cutoff = sorted(date.fromisoformat(d) for d in dates.values())[-4].year
    for key, entry in articles.items():
        if int(entry["year"]) >= cutoff and key not in dates:
            raise ValueError(f"Review the first publication date of {key}")
    ranked = sorted(dates, key=lambda k: (date.fromisoformat(dates[k]), k), reverse=True)
    if len(ranked) > 4 and dates[ranked[3]] == dates[ranked[4]]:
        raise ValueError("Review tied first-online dates at the homepage cutoff")
    keys = ranked[:4]
    dois = [p["doi"].lower() for p in articles.values() if "doi" in p]
    if any("doi" not in articles[key] for key in keys):
        raise ValueError("Review missing recent DOI")
    if any(dois.count(articles[key]["doi"].lower()) > 1 for key in keys):
        raise ValueError("Duplicate article DOI")
    return [(key, articles[key]) for key in keys]


SECTIONS = ("Articles", "Proceedings", "Chapters", "Talks", "Posters", "Thesis")
LINKS = {"url_pdf": "PDF", "url_code": "Code", "url_data": "Data", "url_slides": "Slides"}


def category(key, paper):
    kind = paper["kind"]
    book = paper.get("booktitle", "")
    note = paper.get("note", "")
    if kind == "article":
        return "Articles"
    if kind in ("mastersthesis", "phdthesis"):
        return "Thesis"
    if note.startswith("Poster presentation") and "AIChE Annual Meeting" not in book:
        return "Posters"
    if note.startswith("Oral presentation") or ("AIChE Annual Meeting" in book and not note):
        return "Talks"
    if kind == "incollection" and book == "Handbook of Smart Energy Systems":
        return "Chapters"
    if (kind, book) in {
        ("incollection", "Computer Aided Chemical Engineering"),
        ("incollection", "Foundations of Computer-Aided Process Operations"),
        ("inproceedings", "Systems and Control Transactions"),
    }:
        return "Proceedings"
    raise ValueError(f"Review publication type for {key}")


def text(value):
    value = value.replace(r"\&", "&").replace(r"\~n", "ñ").replace(r"\c{c}", "ç")
    value = value.replace(r"\textendash", "–").replace("--", "–")
    return escape(value.replace("{", "").replace("}", ""))


def authors(value):
    names = []
    for name in value.split(" and "):
        if name == "others":
            names.append("et al.")
            continue
        family, given = name.split(", ", 1)
        initials = " ".join("-".join(part[0]+"." for part in word.split("-"))
                            for word in text(given).replace(".", " ").split())
        label = f"{text(family)}, {initials}"
        names.append(f"<strong>{label}</strong>" if label == "Kakodkar, R." else label)
    return "; ".join(names)


def public_link(url, label):
    if not re.fullmatch(r"https://[^/\s]+/[^\s]*", url):
        raise ValueError(f"Review public link {url}")
    return f'<a href="{escape(url)}">{label}</a>'


def citation(key, paper):
    doi = paper.get("doi")
    url = paper.get("url") or paper.get("url_pdf")
    if doi:
        canonical = f"https://doi.org/{doi}"
        if not re.fullmatch(r"10\.\d{4,9}/[-.\w()/]+", doi) or paper.get("url", canonical) != canonical:
            raise ValueError(f"Check public DOI for {key}")
        url = canonical
    title = f'<span class="paper-title">{text(paper["title"]).rstrip(".")}</span>'
    if url:
        title = public_link(url, title)
    year = str(int(paper["year"]))
    venue = paper.get("journal") or paper.get("booktitle") or paper.get("note", "")
    venue = text(re.sub(rf"\b{year}\s*", "", venue))
    if paper["kind"].endswith("thesis"):
        degree = "Doctoral dissertation" if paper["kind"] == "phdthesis" else "Master’s thesis"
        venue = f'{degree}, {text(paper["school"])}'
    elif venue:
        venue = f"<cite>{venue}</cite>"
    volume = f'<i>{text(paper["volume"])}</i>' if "volume" in paper else ""
    if "number" in paper:
        volume += f' ({text(paper["number"])})'
    pages = re.sub("-+", "–", text(paper.get("pages") or paper.get("eid") or paper.get("article_number", "")))
    details = ", ".join(filter(None, [f"<b>{year}</b>", volume.strip(), pages]))
    return (f'<p class="citation">{authors(paper["author"])} {title}. '
            f'{venue} {details}.</p>')


def item(key, paper):
    links = " ".join(public_link(paper[field], label) for field, label in LINKS.items() if field in paper)
    words = text(paper["author"])
    return f'''<li id="{key}" data-year="{int(paper['year'])}" data-words="{words} {escape(paper.get('doi',''))}">
{citation(key, paper)}
<div class="actions">
<a href="./#{key}" aria-label="Permanent link to {key}">Permalink</a>
<button hidden data-action="citation">Copy citation</button>
{links}
<details><summary>BibTeX</summary>
<pre>{escape(paper['raw'])}</pre>
<button hidden data-action="bib">Copy</button>
<button hidden data-action="download">Download</button>
</details>
</div></li>'''


def sections(entries, dates):
    groups = {name: [] for name in SECTIONS}

    def order(key):
        return int(entries[key]["year"]), dates.get(key, ""), key

    for key in sorted(entries, key=order, reverse=True):
        paper = entries[key]
        groups[category(key, paper)].append(item(key, paper))
    return "\n".join(
        f'<section data-type="{name}"><h2>{name} (<span>{len(items)}</span>)</h2>'
        f'<ol>{"".join(items)}</ol></section>' for name, items in groups.items() if items)


def identity(blob):
    return sha1(b"blob %d\0" % len(blob) + blob, usedforsecurity=False).hexdigest()


def snapshot():
    blob = (DATA / "publications.bib").read_bytes()
    edition = json.loads((DATA / "edition.json").read_text(encoding="utf-8"))
    if identity(blob) != edition["blob"]:
        raise ValueError("The bibliography differs from its reviewed source")
    return records(blob), edition["article_dates"]
