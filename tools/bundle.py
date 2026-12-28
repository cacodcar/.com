"""Pack the static site into a single HTML file that works offline."""
from base64 import b64encode
from pathlib import Path
import mimetypes
import re
import sys

ROOT = Path(__file__).resolve().parents[1] / "dist"
ASSETS = ROOT / "assets"


def data_uri(filename):
    mime = mimetypes.guess_type(filename)[0]
    if not mime:
        raise ValueError(filename)
    data = b64encode((ASSETS / filename).read_bytes()).decode("ascii")
    return f"data:{mime};base64,{data}"


def bundle():
    html = (ROOT / "index.html").read_text(encoding="utf-8")
    css = (ASSETS / "site.css").read_text(encoding="utf-8")
    license_text = (ASSETS / "OFL.txt").read_text(encoding="utf-8")
    css = re.sub(r'url\("([\w.-]+)"\)', lambda m: f'url("{data_uri(m[1])}")', css)
    html = re.sub(r'<link rel="stylesheet" href="assets/site\.css\?v=[a-f0-9]+">',
                  lambda _: f"<!-- {license_text} -->\n<style>\n{css}</style>", html)
    html = re.sub(r'<script src="assets/([\w.-]+)(?:\?v=[a-f0-9]+)?"></script>',
                  lambda m: "<script>\n" + (ASSETS / m[1]).read_text(encoding="utf-8") + "</script>", html)
    return re.sub(r'"assets/([\w.-]+)"', lambda m: f'"{data_uri(m[1])}"', html)


if __name__ == "__main__":
    Path(sys.argv[1]).write_text(bundle(), encoding="utf-8")
