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
for f in sorted(SRC.glob("slide_*.html")):          # slides only; page_*/deck.html carry the script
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

# One slides-only file (no script): each standalone slide in its own frame, in presentation order, scaled to the window.
def order(f):
    sid = f.stem.split("_", 1)[1]
    app = sid.startswith("A")
    num = int(re.sub(r"\D", "", sid))
    return (app, num, sid)


frames = []
for f in sorted(OUT.glob("slide_*.html"), key=order):
    doc = f.read_text(encoding="utf-8").replace("&", "&amp;").replace('"', "&quot;")
    frames.append(f'<div class="s"><iframe srcdoc="{doc}" title="{f.stem}" scrolling="no"></iframe></div>')
(OUT / "slides.html").write_text(f"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>Where Will It Travel? (slides)</title><style>
body{{margin:0;background:#3a3a3a}} .s{{width:1920px;height:1080px;margin:0 auto 24px;transform-origin:top left;overflow:hidden}}
iframe{{width:1920px;height:1080px;border:0;display:block}}
@media print{{@page{{size:1920px 1080px;margin:0}} body{{background:none}} .s{{margin:0;transform:none!important;height:1080px!important;break-after:page}}}}
</style></head><body>{"".join(frames)}<script>
function fit(){{const k=Math.min(1,(innerWidth-40)/1920);document.querySelectorAll('.s').forEach(s=>{{s.style.transform=`scale(${{k}})`;
s.style.marginLeft=((innerWidth-1920*k)/2)+'px';s.style.marginBottom=(24-1080*(1-k))+'px'}})}}addEventListener('resize',fit);fit();
</script></body></html>""", encoding="utf-8")
print("slides.html:", len(frames), "slides,", f"{(OUT / 'slides.html').stat().st_size / 1e6:.1f} MB", [f.split('"')[0] for f in re.findall(r'title="(slide_[^"]+)', (OUT / "slides.html").read_text(encoding="utf-8"))])
