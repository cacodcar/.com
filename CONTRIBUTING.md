# Working on cacodcar.com

The homepage, Publications, inFAQs and Etc. build together as one static site. Serve the contents of `dist/` at a domain root or in a subdirectory. Styling, fonts, images, motion and search are local.

## Preview

Use Python 3.10 or later from the repository root. The checked-in Quarto output supports offline Python-only builds. Install Quarto 1.9.38 to edit articles.

```sh
python3 tools/build.py
python3 -m http.server 8000 --bind 127.0.0.1 --directory dist
```

Open http://127.0.0.1:8000/ in a browser. For a single file that also works over a local file URL, run the following after building.

```sh
python3 tools/bundle.py Cacodcar-Homepage.html
```

The bundle contains only the homepage. Use the local server above to explore the full site, including the bibliography, inFAQs and Etc.

The bundle embeds Cormorant Garamond from @fontsource-variable/cormorant-garamond 6.0.1. The Scholar icon uses the Google Scholar glyph from [Academicons 1.9.4](https://jpswalsh.github.io/academicons/). Both fonts use the SIL Open Font License 1.1. The GitHub mark from @primer/octicons 19.44.0 and the filled envelope from [Tabler Icons](https://github.com/tabler/tabler-icons) include their MIT notices in the SVG files.

## Editing

* Edit shared navigation and assets in `src/layout.html`, homepage content in `src/index.html` and publication controls in `src/bibliography/index.html`. Run `python3 tools/build.py` after changes. Keep the generated pages with their sources.
* Search indexes links, image names, menu groups and keywords in the rendered HTML. Every page includes all published inFAQs articles in its search index.
* Edit the styles and scripts directly in `dist/assets/`. The `tide.js` file stores the desktop island outline, phone outline, sand and stars. The desktop profile follows the original beach diagonal. The phone profile uses thousandths of the viewport width, with space reserved below the wordmark.
* In `shore.js`, closely spaced waves near the foam give way to wider gaps behind the name, introduction and profile links. A new crest enters from the lower left every four seconds. It travels through the contours, slows down as they get closer together and passes beneath the foam. Each crest keeps moving toward the sand across the 12-second loop.
* Each visit gets a fresh arrangement of sand and stars. A seed chosen on page load keeps the sand in place through resizes. The script caches the foam and calculates when a crest reaches each point on the beach. That timing drives the grains up the beach and back. Grains farther inland move less and respond later. Sand glints and stars pulse independently.
* The water layer uses the device pixel ratio up to 4×, with a 4,800-pixel width limit and a 9.5-megapixel area budget. The full-page star layer has its own resolution limit.
* Motion starts automatically unless the device requests reduced motion. A circled play icon means the waves are paused. Press it to play. A pair of pause bars means motion is on. Playback stops in a hidden tab and resumes on return unless paused. The static image remains available if canvas initialization fails.

## Apps

Each app gets a folder under [apps/](apps/). The build copies `apps/<name>/public/` to `dist/apps/<name>/`. Git ignores this generated output. Keep each app’s tests, notes and build tools alongside its `public/` folder.

## Writing inFAQs

Edit articles in this repository under `src/inFAQs/`. The Quarto sources, figures and generated articles live together here.

1. Edit an existing `.qmd` file or add a new one with a lowercase, hyphenated filename. Include a title, author, YYYY-MM-DD date and optional search keywords in the front matter. Store figures under `src/inFAQs/assets/`.
2. The homepage shows up to four published questions, newest first. The inFAQs navigation link and **All Questions →** open the full archive. Set `draft: true` to exclude a post from these lists and search.
3. Run `python3 tools/build.py` from the repository root. When the source changes, this runs Quarto and refreshes the HTML in `src/inFAQs/_rendered/` and the article index in `src/questions.json` automatically. Keep these generated files with the source for offline builds.
4. Review `/inFAQs/` and the article pages under `dist/inFAQs/`. These pages share the site header, navigation, local fonts and search. The reading area uses a still shoreline. Equations use native MathML with the original TeX embedded.

## Editing Etc.

Edit `src/etc/index.html` and rebuild to update `/etc/`. The `ETC` entries in `tools/build.py` supply the shared dropdown, the links below the page title and the redirects from `/etc/my-art/`, `/etc/playlists/`, `/etc/quizzes/` and `/etc/in-media/`. Keep the section IDs in the template in sync with those entries.

The sketchbook PDF and four full spreads live in `dist/assets/sketchbook/`. The gallery frames each drawing with CSS. Select a drawing to see the full spread, use the arrow keys to navigate and press Escape to close. With JavaScript disabled, each drawing links directly to the image. Regenerate the spreads from the PDF with Poppler if needed.

```sh
pdftoppm -jpeg -jpegopt quality=89 -scale-to 1600 dist/assets/sketchbook/italy.pdf dist/assets/sketchbook/italy
```

The Music I Like section uses Spotify’s dark playlist player. Update both the embed and the direct link in `src/etc/index.html` if the playlist changes. The direct link also works when a browser blocks embeds or the player would be narrower than 280 pixels. The quiz post, slides and video open on their original services.

## Publications

The [existing review workflow](https://github.com/cacodcar/cacodcar.github.io/blob/master/bibliography/README.md) owns discovery, corrections and link verification. After approval, use the full merged commit ID and the Git blob ID of its `bibliography/publications.bib`. The refresh command needs Git and network access. For example, to check the original edition:

```sh
python3 tools/refresh.py 737234a9431bbe54baea967646b6270963aae76f 69677035c23b5e895898fa0e8b8ee4460aad579b --dry-run
```

Review the records, links, online dates and homepage order. Repeat with the approved IDs without `--dry-run` to replace the local snapshot and edition together. Run `python3 tools/build.py` offline to generate both pages. Neither command publishes anything.

The importer expects one braced field per line. It reuses reviewed dates when keys and DOIs match and requests Crossref's published-online date for new articles and any older candidates that need ranking. Citation years remain unchanged. For missing or disputed metadata, verify the publisher date and pass `--dates reviewed.json` with a JSON object mapping citation keys to YYYY-MM-DD strings. A tie spanning fourth place requires review. Check unfamiliar venues in `tools/publications.py` before extending the classification rules.

Open `/bibliography/` to filter the full static list. Entries sort by citation year, then known online date and key. The homepage ranks articles by online date alone. Downloads preserve each original record. Review snapshot-specific test expectations when changing editions.

## Tests

Run from the project root with Python and Node.js.

```sh
python3 -m unittest discover -s tests -v
for script in dist/assets/*.js; do node --check "$script"; done
```

To run the browser checks against both builds, make a temporary preview directory outside the repository.

```sh
preview=$(mktemp -d)
cp -R dist/. "$preview/"
python3 tools/bundle.py "$preview/standalone.html"
cp tests/layout.html "$preview/test.html"
python3 -m http.server 8001 --bind 127.0.0.1 --directory "$preview"
```

Open http://127.0.0.1:8001/test.html. Check the table and the animation result. The tests replace the motion media query in temporary copies to verify automatic playback and reduced motion independently. Use the buttons to inspect the layouts. Also check keyboard navigation and focus return, on-device touch targets, motion and battery use before launch.

## GitHub Pages

Under **Settings → Pages**, choose **GitHub Actions** as the source. Every merge or direct push to `main` starts [Publish website](https://github.com/cacodcar/.com/actions/workflows/pages.yml). Once the build and checks pass, GitHub Pages publishes only `dist/`. Changes on other branches stay off the live site.

To republish the current version without a new commit, select **Actions → Publish website → Run workflow** and choose `main`.
