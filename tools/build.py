"""Build the static site with shared navigation and page layout."""
from hashlib import sha256
from html import escape
import json
from pathlib import Path
import re
import shutil

if __package__:
    from . import publications, questions
else:
    import publications
    import questions

PROJECT = Path(__file__).resolve().parents[1]
SOURCE = PROJECT / "src"
ARCHIVE = "inFAQs/"
# Previous Google Sites path, section ID, display name.
ETC = (
    ("my-art", "art-i-made", "Art I Made"),
    ("playlists", "music-i-like", "Music I Like"),
    ("quizzes", "quizzes", "Quizzes"),
    ("in-media", "in-media", "In Media"),
)


def etc_links(prefix):
    return "\n".join(f'<a href="{prefix}#{anchor}">{label}</a>' for _, anchor, label in ETC)


def etc_redirects():
    for path, anchor, label in ETC:
        target = f"../#{anchor}"
        yield f"etc/{path}/index.html", (
            '<!doctype html>\n<html lang="en"><meta charset="utf-8">\n'
            f'<title>{label} · cacodcar.com</title>\n'
            f'<meta http-equiv="refresh" content="0;url={target}">\n'
            f'<a href="{target}">{label}</a></html>\n'
        )


def question_links(data, root):
    links = {}
    for post in data["published"]:
        slug = post["slug"]
        if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", slug) or slug in links or slug == "index":
            raise ValueError(f"Invalid or duplicate slug {slug!r}")
        title = escape(post["title"].strip(), quote=False)
        if not title:
            raise ValueError(f"Missing title for {slug}")
        keywords = escape(post.get("keywords", ""))
        links[slug] = f'<a href="{root}{ARCHIVE}{slug}.html" data-keywords="{keywords}">{title}</a>'
    return list(links.values())


def fill(template, regions):
    for marker, value in regions.items():
        token = "{{" + marker + "}}"
        if token not in template:
            raise ValueError(f"Missing {token} marker")
        template = template.replace(token, value)
    return template


def versioned_asset(name):
    """Keep cached styles and navigation in sync with the page markup."""
    content = (PROJECT / "dist" / "assets" / name).read_bytes()
    return f"{name}?v={sha256(content).hexdigest()[:12]}"


def layout(content, links, title, root, *, kind="", script="", metadata=""):
    template = (SOURCE / "layout.html").read_text(encoding="utf-8")
    quiet = kind in {"reading", "archive"}
    css = "reading" if quiet else kind
    template = re.sub(r"{{#motion}}\n(.*?){{/motion}}\n", "" if quiet else r"\1", template, flags=re.S)
    return fill(template, {
        "title": escape(title),
        "metadata": metadata or f'<meta name="description" content="{escape(title)} · Rahul Kakodkar">',
        "home": root or "#home",
        "root": root,
        "stylesheet": versioned_asset("site.css"),
        "navigation": versioned_asset("navigation.js"),
        "page_class": f' class="{kind}"' if kind else "",
        "extra_css": f'  <link rel="stylesheet" href="../assets/{css}.css">\n' if css else "",
        "script": script,
        "article_index": "\n".join(links),
        "menu_etc": etc_links("" if kind == "etc" else root + "etc/"),
        "content": content,
    })


def render(template, data, snapshot=None, bibliography=False):
    root = "../" if bibliography else ""
    links = question_links(data, root)
    entries, dates = snapshot or publications.snapshot()
    if bibliography:
        years = sorted({p["year"] for p in entries.values()}, reverse=True)
        content = fill(template, {
            "types": "".join(f"<option>{t}</option>" for t in publications.SECTIONS),
            "years": "".join(f"<option>{int(y)}</option>" for y in years),
            "sections": publications.sections(entries, dates),
        })
        return layout(content, links, "Publications", root,
                      script='<script src="../assets/library.js"></script>')
    content = fill(template, {
        "recent_questions": "\n".join(f"<li>{link}</li>" for link in links[:4]),
        "publications": "\n".join(f"<li>{publications.citation(k, p)}</li>"
                                  for k, p in publications.recent(entries, dates)),
    })
    return layout(content, links, "Rahul Kakodkar", root,
                  metadata='<meta name="description" content="Rahul Kakodkar builds software to optimize systems under uncertainty. Explore Energia, Gana, Vaelchi, inFAQs and the bibliography.">')


def build(snapshot=None, bibliography=False, data=None):
    folder = SOURCE / "bibliography" if bibliography else SOURCE
    template = (folder / "index.html").read_text(encoding="utf-8")
    return render(template, data or questions.load(), snapshot, bibliography)


def pages(snapshot, data=None):
    data = data or questions.load()
    links = question_links(data, "../")
    result = {
        "index.html": build(snapshot, data=data),
        "bibliography/index.html": build(snapshot, True, data),
        "etc/index.html": layout(
            fill((SOURCE / "etc/index.html").read_text(encoding="utf-8"), {"sections": etc_links("")}),
            links, "Etc.", "../", kind="etc", script='<script src="../assets/etc.js"></script>',
            metadata='<meta name="description" content="Rahul Kakodkar’s sketchbook, music, quizzes and media appearances.">'),
        ARCHIVE + "index.html": layout(questions.content("index"), links, "inFAQs", "../", kind="archive"),
    }
    for post in data["published"]:
        slug = post["slug"]
        result[ARCHIVE + slug + ".html"] = layout(
            questions.content(slug), links, post["title"] + " – inFAQs", "../", kind="reading",
            metadata=(f'<meta name="author" content="{escape(post["author"])}">\n'
                      f'  <meta name="dcterms.date" content="{escape(post["date"])}">'))
    return result


def build_apps(source, destination):
    """Copy only static app entry points and their browser assets into dist/apps."""
    apps = sorted(source.glob("*/public"))
    for folder in apps:
        name = folder.parent.name
        if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", name):
            raise ValueError(f"Invalid app folder name: {name}")
        if folder.parent.is_symlink() or folder.is_symlink():
            raise ValueError(f"App directories cannot be symlinks: {name}")
        if not (folder / "index.html").is_file():
            raise ValueError(f"Missing app entry point: {folder}/index.html")
        for path in folder.rglob("*"):
            if path.is_symlink() or path.name.startswith(".") or path.name == "node_modules":
                raise ValueError(f"Keep this file outside the public app directory: {path}")

    # This directory is generated. Drop stale routes and assets on each build.
    if destination.exists():
        shutil.rmtree(destination)
    for folder in apps:
        shutil.copytree(folder, destination / folder.parent.name)


def main():
    snapshot = publications.snapshot()
    data = questions.prepare()
    outputs = pages(snapshot, data)
    outputs.update(etc_redirects())
    destination = PROJECT / "dist"
    for path, html in outputs.items():
        output = destination / path
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(html, encoding="utf-8")
    shutil.copytree(questions.PROJECT / "assets", destination / ARCHIVE / "assets", dirs_exist_ok=True)
    build_apps(PROJECT / "apps", destination / "apps")
    questions.INDEX.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
