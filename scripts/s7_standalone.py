"""Self-contained copies of the built slide HTML: every local image (file:/// src) is inlined as a base64 data URI,
so one HTML file opens with its posters and charts on any machine. Reads slides/build, writes slides/standalone."""
import base64
import re
from pathlib import Path
from urllib.parse import unquote, urlparse

ROOT = Path(__file__).resolve().parents[1]
SRC, OUT = ROOT / "slides/build", ROOT / "slides/standalone"
MIME = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".svg": "image/svg+xml"}
cache = {}


def inline(m):
    p = Path(unquote(urlparse(m.group(1)).path).lstrip("/"))
    if p not in cache:
        cache[p] = f"data:{MIME[p.suffix.lower()]};base64," + base64.b64encode(p.read_bytes()).decode()
    return f'src="{cache[p]}"'


OUT.mkdir(exist_ok=True)
missing = []
for f in sorted(SRC.glob("*.html")):
    html = f.read_text(encoding="utf-8")
    try:
        new = re.sub(r'src="(file:///[^"]+)"', inline, html)
    except FileNotFoundError as e:
        missing.append(f"{f.name}: {e.filename}")
        continue
    assert "file:///" not in new, f.name
    (OUT / f.name).write_text(new, encoding="utf-8")
    print(f"{f.name}: {len(new) / 1e6:.1f} MB", flush=True)
print("images inlined:", len(cache), "| missing:", missing or "none")
