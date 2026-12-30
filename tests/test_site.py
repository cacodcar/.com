"""Run from the repository root using python3 -m unittest discover -s tests."""
from html.parser import HTMLParser
import json
import unittest
from urllib.parse import urlsplit

from tools import build, bundle


class Links(HTMLParser):
    def __init__(self, page):
        super().__init__()
        self.ids = set()
        self.urls = []
        self.resources = []
        self.frames = []
        self.image_labels = {}
        self.feed(page)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if "id" in attrs:
            if attrs["id"] in self.ids:
                raise ValueError(attrs["id"])
            self.ids.add(attrs["id"])
        if tag == "a":
            self.urls.append(attrs["href"])
        elif tag == "iframe":
            self.frames.append(attrs)
            self.resources.append(attrs["src"])
        elif tag == "link":
            self.resources.append(attrs["href"])
        elif "src" in attrs:
            self.resources.append(attrs["src"])
            if tag == "img":
                self.image_labels[attrs["src"]] = attrs.get("alt")


class WebsiteTests(unittest.TestCase):
    def test_homepage(self):
        html = build.build()
        self.assertEqual(html, (bundle.ROOT / "index.html").read_text())
        self.assertIn("I build software to optimize systems under uncertainty</p>", html)
        self.assertIn(">My Stuff:</h2>", html)
        self.assertIn("<em>answers to questions nobody asked me</em>:", html)
        self.assertNotIn("test.html", html)
        links = Links(html)
        self.assertEqual(sum("gist.github.com/" in s for s in links.urls), 11)
        for url in links.urls:
            if url.startswith("#"):
                self.assertIn(url[1:], links.ids)
            else:
                self.assertTrue(url.startswith(("https://", "mailto:", "bibliography/", "inFAQs/", "etc/#")))
        for resource in links.resources:
            self.assertTrue((bundle.ROOT / urlsplit(resource).path).is_file())

    def test_profile_links(self):
        home = Links(build.build())
        for icon, label in (("github", "GitHub"), ("scholar", "Google Scholar"),
                            ("linkedin", "LinkedIn"), ("email", "Email")):
            self.assertEqual(home.image_labels[f"assets/{icon}.svg"], label)
        orcid = "https://orcid.org/0000-0002-4139-083X"
        self.assertNotIn(orcid, home.urls)
        self.assertEqual(Links(build.build(bibliography=True)).urls.count(orcid), 1)

    def test_embedded_assets(self):
        page = bundle.bundle()
        self.assertTrue(all(s.startswith("data:") for s in Links(page).resources))
        self.assertEqual(Links(page).urls, Links(build.build()).urls)
        self.assertNotIn("assets/", page)
        self.assertIn("SIL OPEN FONT LICENSE", page)
        self.assertEqual(page.count("data:font/woff2"), 2)

    def test_shore(self):
        source = (bundle.ASSETS / "tide.js").read_text()
        tide = json.loads(source.split("=", 1)[1].strip().rstrip(";"))
        for name, count in [("grains", 1320), ("stars", 540)]:
            self.assertEqual(len(tide[name]), count)

        self.assertGreater(len(tide["coast"]), 100)
        phone = tide["mobile"]
        self.assertTrue(all(a[0] < b[0] for a, b in zip(phone, phone[1:])))
        self.assertLessEqual(phone[0][0], 0)
        self.assertGreaterEqual(phone[-1][0], 1000)
        # The guide crosses just below the wordmark and halfway down the right edge.
        for x, y in [(210, 135), (600, 325), (1000, 515)]:
            nearest = min(phone, key=lambda point: abs(point[0] - x))
            self.assertAlmostEqual(nearest[1], y, delta=12)

    def test_recent_questions(self):
        template = (build.SOURCE / "index.html").read_text()
        posts = [{"slug": f"post-{i}", "title": f"A & B <{i}>"} for i in range(6)]
        for n in (0, 1, 2, 4, 6):
            with self.subTest(published=n):
                page = build.render(template, {"published": posts[:n]})
                section = page.split('id="questions"')[1].split("</section>")[0]
                recent = Links(section.split("<ul>")[1].split("</ul>")[0]).urls
                self.assertEqual(recent, [f"inFAQs/post-{i}.html" for i in range(min(n, 4))])
                self.assertIn('href="inFAQs/">All Questions</a>', section)
                self.assertEqual(page.count("A &amp; B &lt;"), n + min(n, 4))
        with self.assertRaisesRegex(ValueError, "duplicate slug"):
            build.render(template, {"published": posts + [posts[0]]})

class BibliographyTests(unittest.TestCase):
    def setUp(self):
        from tools import publications
        self.source = publications
        self.entries = publications.records((publications.DATA / "publications.bib").read_bytes())
        self.dates = json.loads((publications.DATA / "edition.json").read_text())["article_dates"]

    def test_inventory(self):
        from collections import Counter
        self.assertEqual(Counter(item["kind"] for item in self.entries.values()), {
            "article": 12, "incollection": 5, "inproceedings": 17,
            "misc": 17, "phdthesis": 1, "mastersthesis": 1,
        })
        self.assertEqual(sum("url_pdf" in p for p in self.entries.values()), 8)
        self.assertEqual(sum("doi" in p for p in self.entries.values()), 17)

    def test_homepage_links(self):
        html = build.build()
        self.assertIn('aria-label="Home">...,</a>', html)
        self.assertIn(f'<h2 id="questions"><a href="{build.ARCHIVE}">inFAQs</a>', html)
        self.assertLess(html.index('id="software"'), html.index('id="recent"'))
        self.assertIn('href="bibliography/">Full Bibliography</a>', html)
        dois = [s for s in Links(html).urls if s.startswith("https://doi.org/")]
        self.assertEqual(dois, [self.entries[k]["url"] for k in (
            "doi_d5bb52124bae", "doi_4813ec013665", "sundar2025techno", "montano2025modeling")])
        self.assertEqual(html.count('class="paper-title"'), 4)
        self.assertIn("Computers &amp; Chemical Engineering", html)
        self.assertIn("19937–19952", html)

    def test_integrity(self):
        self.entries["new"] = {"kind": "article", "year": "2027"}
        with self.assertRaisesRegex(ValueError, "publication date"):
            self.source.recent(self.entries, self.dates)
        with self.assertRaisesRegex(ValueError, "Duplicate citation key"):
            self.source.records(b"@article{a,\n}\n\n@article{a,\n}")
        with self.assertRaisesRegex(ValueError, "public DOI"):
            self.source.citation("invalid", {"doi": "10.1000/a", "url": "javascript:void(0)"})

    def test_static_library(self):
        from html import unescape
        import re
        html = build.build(bibliography=True)
        self.assertEqual(html, (bundle.ROOT / "bibliography/index.html").read_text())
        self.assertTrue(self.entries.keys() <= Links(html).ids)
        self.assertEqual(re.findall(r"<h2>(.*?)</h2>", html), list(self.source.SECTIONS))
        groups = re.findall(r'<section data-type="(.*?)">.*?<ol>(.*?)</ol>', html, re.S)
        self.assertEqual([name for name, _ in groups], list(self.source.SECTIONS))
        self.assertEqual([body.count("<li ") for _, body in groups], [12, 5, 1, 28, 5, 2])
        raw = [unescape(s) for s in re.findall(r"<pre>(.*?)</pre>", html, re.S)]
        self.assertCountEqual(raw, [p["raw"] for p in self.entries.values()])
        meetings = [key for key, p in self.entries.items() if "AIChE Annual Meeting" in p["raw"]]
        self.assertEqual(len(meetings), 16)
        for key in meetings:
            self.assertIn(f'id="{key}"', dict(groups)["Talks"])
        self.assertIn("Gençer, E.", html)
        self.assertIn("Pistikopoulos, E. N.", html)
        self.assertIn("<cite>Applied Energy</cite> <b>2026</b>, <i>426</i>, 128714.", html)

    def test_single_snapshot(self):
        def add(block):
            self.entries.update(self.source.records(block.encode()))
            return build.pages((self.entries, self.dates))

        pages = add("""@misc{newtalk,
  author = {Kakodkar, Rahul},
  note = {Oral presentation at a conference},
  title = {New talk},
  year = {2029}
}""")
        self.assertEqual(pages["index.html"], build.build())
        self.assertIn("New talk", pages["bibliography/index.html"])
        self.dates["newarticle"] = "2027-02-03"
        pages = add("""@article{newarticle,
  author = {Kakodkar, Rahul},
  doi = {10.1234/fixture},
  journal = {Example Journal},
  title = {New paper},
  year = {2028}
}""")
        for page in (pages["index.html"], pages["bibliography/index.html"]):
            self.assertIn("New paper", page)
            self.assertIn("<b>2028</b>", page)
        self.assertNotIn(self.entries["montano2025modeling"]["url"], pages["index.html"])

    def test_refresh(self):
        from tools import refresh
        from unittest.mock import patch
        from tempfile import TemporaryDirectory
        from pathlib import Path
        folder = self.source.DATA
        blob = (folder / "publications.bib").read_bytes()
        edition = (folder / "edition.json").read_bytes()
        with TemporaryDirectory() as tmp, patch.object(self.source, "DATA", Path(tmp)), \
                patch.object(refresh, "fetch") as fetch, patch.object(refresh, "online") as online:
            bib = Path(tmp) / "publications.bib"
            meta = Path(tmp) / "edition.json"
            bib.write_bytes(blob)
            meta.write_bytes(edition)
            article = self.entries["doi_d5bb52124bae"]["raw"].replace("doi_d5bb52124bae", "fresh")
            candidate = article.replace("10.1007/s12667-026-00849-5", "10.1234/fixture")
            online.return_value = "2027-01-01"

            def attempt(extra, expected=None):
                fetch.return_value = blob + b"\n\n" + extra.encode()
                refresh.refresh("a"*40, expected or self.source.identity(fetch.return_value), {}, False)

            for extra in [article, candidate.replace("fresh", "doi_d5bb52124bae"),
                          "@misc{unknown,\n  year = {2027}\n}"]:
                with self.assertRaises(ValueError):
                    attempt(extra)
            with self.assertRaisesRegex(ValueError, "blob"):
                attempt(candidate, "0"*40)
            online.return_value = self.dates["montano2025modeling"]
            with self.assertRaisesRegex(ValueError, "tied"):
                attempt(candidate)
            self.assertEqual((bib.read_bytes(), meta.read_bytes()), (blob, edition))
            online.return_value = "2027-01-01"
            with patch("builtins.print"):
                attempt(candidate)
            online.assert_called_with("10.1234/fixture")
            entries, dates = self.source.snapshot()
            self.assertEqual(self.source.recent(entries, dates)[0][0], "fresh")

    def test_online_metadata(self):
        from tools import refresh
        from io import BytesIO
        from unittest.mock import patch
        doi = "10.1234/fixture"
        for parts in [[], [[2027]], [[2027, 1, 1], [2027, 1, 2]], [[2027, 1, 1]]]:
            record = {"DOI": doi, "published-online": {"date-parts": parts}}
            response = BytesIO(json.dumps({"message": record}).encode())
            with patch.object(refresh, "urlopen", return_value=response):
                if parts == [[2027, 1, 1]]:
                    self.assertEqual(refresh.online(doi), "2027-01-01")
                else:
                    with self.assertRaises(ValueError):
                        refresh.online(doi)


class EtcTests(unittest.TestCase):
    sections = {
        "my-art": "art-i-made", "playlists": "music-i-like",
        "quizzes": "quizzes", "in-media": "in-media",
    }

    def test_section_links(self):
        from urllib.parse import urljoin
        outputs = build.pages(build.publications.snapshot())
        page = outputs["etc/index.html"]
        anchors = ["#" + anchor for anchor in self.sections.values()]
        contents = page.split('aria-label="On this page">')[1].split("</div>")[0]
        self.assertEqual(Links(contents).urls, anchors)
        for anchor in anchors:
            self.assertIn(anchor[1:], Links(page).ids)
        for path, html in outputs.items():
            with self.subTest(page=path):
                menu = html.split("<summary>etc.</summary>")[1].split("</details>")[0]
                base = "/project/" + path.removesuffix("index.html")
                self.assertEqual([urljoin(base, url) for url in Links(menu).urls],
                                 ["/project/etc/" + anchor for anchor in anchors])

    def test_previous_paths(self):
        from urllib.parse import urljoin
        redirects = dict(build.etc_redirects())
        for path, anchor in self.sections.items():
            name = f"etc/{path}/index.html"
            html = redirects[name]
            self.assertEqual(html, (bundle.ROOT / name).read_text())
            target, = Links(html).urls
            self.assertEqual(urljoin("/project/" + name, target), "/project/etc/#" + anchor)
            self.assertIn(f'http-equiv="refresh" content="0;url={target}"', html)

    def test_artwork_and_external_links(self):
        html = (bundle.ROOT / "etc/index.html").read_text()
        links = Links(html)
        self.assertIn("../assets/sketchbook/italy.pdf", links.urls)
        for number in range(1, 5):
            image = f"../assets/sketchbook/italy-{number}.jpg"
            self.assertIn(image, links.urls)
            self.assertIn(image, links.resources)
        self.assertIn("https://www.youtube.com/watch?v=TUFZQwrnWwM&t=504s", links.urls)
        self.assertTrue(any(url.startswith("https://seqc.blogspot.com/") for url in links.urls))
        self.assertTrue(any(url.startswith("https://docs.google.com/presentation/") for url in links.urls))

    def test_spotify_playlist(self):
        links = Links((bundle.ROOT / "etc/index.html").read_text())
        playlist = "playlist/3jK9NgNNSvX38OWkdyA6dq"
        self.assertIn("https://open.spotify.com/" + playlist, links.urls)
        frame, = links.frames
        self.assertEqual(frame["src"], "https://open.spotify.com/embed/" + playlist + "?theme=0")
        self.assertIn("Spotify", frame["title"])
        self.assertEqual(frame["loading"], "lazy")
        self.assertIn("encrypted-media", frame["allow"])
        self.assertNotIn("autoplay", frame["allow"])


class QuestionsTests(unittest.TestCase):
    def test_shared_navigation(self):
        from tools import questions, publications
        from urllib.parse import urljoin
        data = questions.load()
        self.assertEqual(data["source_hash"], questions.fingerprint())
        articles = ["inFAQs/" + post["slug"] + ".html" for post in data["published"]]
        outputs = build.pages(publications.snapshot())
        self.assertTrue(set(articles) <= outputs.keys())
        for path, html in outputs.items():
            with self.subTest(page=path):
                self.assertEqual(html, (bundle.ROOT / path).read_text(encoding="utf-8"))
                self.assertNotIn("cacodcar.github.io/inFAQs", html)
                nav = html.split("<nav ")[1].split("</nav>")[0]
                self.assertNotIn("<summary>inFAQs", nav)
                self.assertNotIn("All Questions", nav)
                self.assertNotIn("/resources/examples/", nav)
                self.assertIn(">inFAQs,</a>", nav)
                targets = [urljoin(path, url) for url in Links(nav).urls]
                self.assertEqual(targets.count("inFAQs/"), 1)
                self.assertTrue(set(articles).isdisjoint(targets))
                index = html.split('id="article-index" hidden>')[1].split("</div>")[0]
                self.assertEqual([urljoin(path, url) for url in Links(index).urls], articles)
                page = Links(html)
                for url in page.urls + page.resources:
                    if url.startswith("#"):
                        self.assertIn(url[1:], page.ids)
                    elif not urlsplit(url).scheme:
                        target = urljoin("/project/" + path, url)
                        self.assertTrue(target.startswith("/project/"))
                        local = bundle.ROOT / urlsplit(target).path.removeprefix("/project/")
                        self.assertTrue((local / "index.html" if local.is_dir() else local).is_file(), url)
                if path.startswith("inFAQs/"):
                    self.assertNotIn("shore.js", html)
                    self.assertIn("../assets/reading.css", page.resources)
                    self.assertIn("../assets/" + build.versioned_asset("navigation.js"), page.resources)
        self.assertIn("Answers to questions nobody asked me.", outputs["inFAQs/index.html"])
        archive = outputs["inFAQs/index.html"].split('<ul class="article-list">')[1].split("</ul>")[0]
        self.assertEqual([urljoin("inFAQs/", url) for url in Links(archive).urls], articles)

    def test_math_and_figures(self):
        from html import unescape
        import re
        from tools import questions
        slug = "why-is-buying-and-selling-apples-hard"
        html = questions.content(slug)
        source = (questions.PROJECT / (slug + ".qmd")).read_text(encoding="utf-8")
        equations = re.findall(r"\$\$(.*?)\$\$", source, re.S)
        annotations = re.findall(r'<annotation encoding="application/x-tex">(.*?)</annotation>', html, re.S)
        self.assertEqual(len(equations), 13)
        self.assertEqual([unescape(eq).strip() for eq in annotations], [eq.strip() for eq in equations])
        self.assertEqual(html.count('tabindex="0"'), len(equations))
        self.assertEqual(html.count("<figcaption>"), 2)
        for figure in ("single-price", "wholesale-discount"):
            self.assertRegex(html, f'<img src="assets/figures/{figure}.png" alt="[^"]+"')

    def test_new_article(self):
        from pathlib import Path
        import shutil
        import subprocess
        import sys
        from tempfile import TemporaryDirectory
        if not shutil.which("quarto"):
            self.skipTest("Quarto is needed to test new article rendering")
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            for folder in ("tools", "src"):
                shutil.copytree(build.PROJECT / folder, root / folder,
                                ignore=shutil.ignore_patterns(".quarto", "_rendered", "_menu.json"))
            (root / "dist/assets").mkdir(parents=True)
            for asset in ("site.css", "navigation.js"):
                shutil.copy(bundle.ASSETS / asset, root / "dist/assets")
            (root / "src/inFAQs/example.qmd").write_text("""---
title: "Supply & demand?"
date: 2030-03-14
author: Sample Author
keywords: economics
---

Sample article.
""", encoding="utf-8")
            for name, date in (("earlier", "2028-01-12"), ("newest", "2032-06-15"), ("draft", "2033-01-01")):
                (root / f"src/inFAQs/{name}.qmd").write_text(
                    f"---\ntitle: {name}\nauthor: Author\ndate: {date}\n"
                    f"draft: {str(name == 'draft').lower()}\n---\n\nSample.\n", encoding="utf-8")
            subprocess.run([sys.executable, "tools/build.py"], cwd=root, check=True, capture_output=True)
            new = (root / "dist/inFAQs/example.html").read_text(encoding="utf-8")
            self.assertIn("Sample article.", new)
            self.assertIn('content="Sample Author"', new)
            redirects = dict(build.etc_redirects())
            for path in (root / "dist").rglob("*.html"):
                if path.relative_to(root / "dist").as_posix() in redirects:
                    continue
                html = path.read_text(encoding="utf-8")
                index = html.split('id="article-index" hidden>')[1].split("</div>")[0]
                self.assertIn("Supply &amp; demand?", index)
                self.assertNotIn("draft.html", index)
            archive = (root / "dist/inFAQs/index.html").read_text(encoding="utf-8")
            articles = Links(archive.split('<ul class="article-list">')[1].split("</ul>")[0]).urls
            self.assertEqual(articles[:3], ["newest.html", "example.html", "earlier.html"])
            self.assertNotIn("draft.html", articles)
            home = (root / "dist/index.html").read_text(encoding="utf-8")
            recent = home.split('id="questions"')[1].split("<ul>")[1].split("</ul>")[0]
            self.assertEqual(Links(recent).urls, ["inFAQs/" + url for url in articles[:4]])
