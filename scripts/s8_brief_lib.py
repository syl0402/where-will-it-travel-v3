"""Shared layout for the two team briefs (A4 portrait, fixed pages so every page can be checked for overflow).
Content lives in s8_project_brief.py and s8_explanation_brief.py; numbers come from results/results.json.
Render: HTML pages -> Edge print-to-pdf (via a temp file) + one PNG preview per page + an overflow check (Edge --dump-dom)."""
import json
import os
import re
import subprocess
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
R = json.loads((ROOT / "results/results.json").read_text(encoding="utf-8"))
OUT = ROOT / "briefs"
EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
GREEN, INK, MUTED, RED, GOLD = "#2E5E45", "#1F2420", "#6B7068", "#B4443A", "#C9A23A"

h10 = lambda x: f"{x * 10:.2f}"                     # P@10 -> hits out of 10
d10 = lambda x: f"{x * 10:+.2f}".replace("+0.00", "0.00").replace("-0.00", "0.00")   # no signed zero
ci10 = lambda c: f"[{c[0] * 10:.2f}, {c[1] * 10:.2f}]"
pct = lambda x: f"{x * 100:.0f}%"

CSS = """
@page{size:210mm 297mm;margin:0}
*{box-sizing:border-box}
body{margin:0;background:#fff;font-family:'Segoe UI','Malgun Gothic',sans-serif;color:#1F2420;-webkit-print-color-adjust:exact;print-color-adjust:exact}
.page{width:210mm;height:297mm;padding:13mm 15mm 10mm 15mm;display:flex;flex-direction:column;page-break-after:always;overflow:hidden;position:relative}
.page:last-child{page-break-after:auto}
.hdr{flex:none;display:flex;justify-content:space-between;font-size:10.5px;color:#6B7068;border-bottom:1px solid #DCD8CE;padding-bottom:5px;margin-bottom:10px;font-family:'Malgun Gothic','Segoe UI',sans-serif}
.body{flex:1;min-height:0;overflow:hidden;font-family:'Malgun Gothic','Segoe UI',sans-serif;font-size:12.6px;line-height:1.62}
.ftr{flex:none;display:flex;justify-content:space-between;font-size:10px;color:#6B7068;padding-top:6px;border-top:1px solid #EEE}
h1{font-size:23px;margin:0 0 4px 0;color:#1F2420;line-height:1.25;font-family:'Segoe UI','Malgun Gothic',sans-serif}
.lead{font-size:14px;color:#2E5E45;font-weight:700;margin:0 0 8px 0;line-height:1.45}
h2{font-size:16px;margin:12px 0 6px 0;color:#2E5E45;display:flex;align-items:center;gap:8px;border-bottom:1.5px solid #CBD8CE;padding-bottom:4px}
h2 .n{background:#2E5E45;color:#fff;font-size:12px;border-radius:4px;padding:1px 7px}
h3{font-size:13.6px;margin:9px 0 3px 0;color:#1F2420}
p{margin:0 0 6px 0}
ul{margin:0 0 6px 0;padding-left:18px}li{margin:1px 0}
b.g{color:#2E5E45}b.r{color:#B4443A}
.box{border-radius:6px;padding:7px 11px;margin:6px 0;font-size:12.2px;line-height:1.55}
.box .k{font-size:10.5px;font-weight:700;letter-spacing:.6px;text-transform:uppercase;margin-bottom:2px}
.key{background:#E8EDE6}.key .k{color:#2E5E45}
.read{background:#FBF6EA;border-left:3px solid #C9A23A}.read .k{color:#7A5B12}
.warn{background:#F6E9E6;border-left:3px solid #B4443A}.warn .k{color:#B4443A}
.q{background:#F3F5F8;border-left:3px solid #6B7068}.q .k{color:#4A5260}
table.t{border-collapse:collapse;width:100%;margin:5px 0 7px 0;font-size:11.4px;line-height:1.4}
table.t th{background:#E8EDE6;color:#1F2420;font-weight:700;padding:4px 6px;text-align:left;border-bottom:1.5px solid #9DB3A3}
table.t td{padding:3.5px 6px;border-bottom:1px solid #E2E0DA;vertical-align:top}
table.t td.n,table.t th.n{text-align:right;white-space:nowrap}
table.t tr.hl td{background:#F6EFD8;font-weight:700}
.fig{margin:6px 0 4px 0}
.fig .ft{font-size:12.4px;font-weight:700;color:#1F2420;margin-bottom:3px}
.fig img{display:block;margin:0 auto;max-width:100%;object-fit:contain}
.cap{font-size:11px;color:#4F554E;line-height:1.5;margin-top:3px}
.cap b{color:#1F2420}
.row{display:flex;gap:12px;align-items:flex-start}.row>*{flex:1;min-width:0}
.tiles{display:flex;gap:8px;margin:6px 0}
.tile{flex:1;background:#F3F1EC;border-radius:6px;padding:6px 9px}
.tile .v{font-size:21px;font-weight:700;color:#2E5E45;line-height:1.15;font-family:'Segoe UI',sans-serif}
.tile .l{font-size:10.6px;color:#4F554E;line-height:1.35}
.flow{display:flex;align-items:stretch;gap:4px;margin:6px 0}
.flow .s{flex:1;background:#E8EDE6;border-radius:5px;padding:5px 7px;font-size:10.8px;line-height:1.4}
.flow .s b{display:block;color:#2E5E45;font-size:11.4px}
.flow .a{flex:none;align-self:center;color:#2E5E45;font-weight:700}
.small{font-size:11px;color:#4F554E}
.src{font-size:10px;color:#8A8F87}
"""


def uri(p):
    return (ROOT / p).as_uri()


def fig(path, title, cap="", h=None, w=None):
    st = (f"max-height:{h}px;" if h else "") + (f"width:{w};" if w else "")
    return (f'<div class="fig"><div class="ft">{title}</div><img src="{uri(path)}" style="{st}">'
            + (f'<div class="cap">{cap}</div>' if cap else "") + "</div>")


def table(head, rows, num=(), hl=(), widths=None):
    wd = lambda i: f' style="width:{widths[i]}"' if widths else ""
    th = "".join(f'<th class="{"n" if i in num else ""}"{wd(i)}>{h}</th>' for i, h in enumerate(head))
    tr = "".join(f'<tr class="{"hl" if k in hl else ""}">' + "".join(f'<td class="{"n" if i in num else ""}">{c}</td>' for i, c in enumerate(r)) + "</tr>"
                 for k, r in enumerate(rows))
    return f'<table class="t"><tr>{th}</tr>{tr}</table>'


def box(kind, title, html):
    return f'<div class="box {kind}">' + (f'<div class="k">{title}</div>' if title else "") + f"{html}</div>"


def h2(n, title):
    return f'<h2><span class="n">{n}</span>{title}</h2>'


def tiles(items):
    return '<div class="tiles">' + "".join(f'<div class="tile"><div class="v">{v}</div><div class="l">{l}</div></div>' for v, l in items) + "</div>"


def flow(steps):
    return '<div class="flow">' + '<span class="a">→</span>'.join(f'<div class="s"><b>{a}</b>{b}</div>' for a, b in steps) + "</div>"


CHECK_JS = """<script>
window.addEventListener('load',()=>{document.querySelectorAll('.page').forEach((p,i)=>{const b=p.querySelector('.body');
const over=b.scrollHeight-b.clientHeight;p.setAttribute('data-over',String(over));
const imgs=[...p.querySelectorAll('img')].filter(im=>!im.complete||im.naturalWidth===0).length;p.setAttribute('data-badimg',String(imgs));});
document.body.setAttribute('data-done','1');});</script>"""


def build(name, doc_title, pages):
    """pages: list of (section label, html). Writes briefs/<name>.html/.pdf and briefs/pages/<name>_NN.png."""
    OUT.mkdir(exist_ok=True)
    (OUT / "pages").mkdir(exist_ok=True)
    (OUT / "build").mkdir(exist_ok=True)
    n = len(pages)
    divs = [f'<div class="page"><div class="hdr"><span>Where Will It Travel? v3 · {doc_title}</span><span>{lab}</span></div>'
            f'<div class="body">{body}</div><div class="ftr"><span>숫자 출처: results/results.json (v3 최종)</span><span>{k + 1} / {n}</span></div></div>'
            for k, (lab, body) in enumerate(pages)]
    head = f'<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8"><title>{doc_title}</title><style>{CSS}</style></head><body>'
    html_path = OUT / f"{name}.html"
    html_path.write_text(head + "".join(divs) + "</body></html>", encoding="utf-8")
    # overflow and image check
    chk = OUT / "build" / f"{name}_check.html"
    chk.write_text(head + "".join(divs) + CHECK_JS + "</body></html>", encoding="utf-8")
    dom = subprocess.run([EDGE, "--headless=new", "--disable-gpu", "--allow-file-access-from-files", "--virtual-time-budget=8000", "--window-size=794,1123",
                          "--dump-dom", chk.as_uri()], capture_output=True, timeout=180).stdout.decode("utf-8", "ignore")
    over = [int(x) for x in re.findall(r'data-over="(-?\d+)"', dom)]
    bad = [int(x) for x in re.findall(r'data-badimg="(\d+)"', dom)]
    # PDF via temp file (fails loudly if the target is locked)
    tmp = OUT / "build" / f"{name}_tmp.pdf"
    tmp.unlink(missing_ok=True)
    subprocess.run([EDGE, "--headless=new", "--disable-gpu", "--no-pdf-header-footer", "--allow-file-access-from-files", f"--print-to-pdf={tmp}", html_path.as_uri()],
                   check=True, capture_output=True, timeout=300)
    assert tmp.exists() and tmp.stat().st_size > 0, "Edge did not write the PDF"
    pdf = OUT / f"{name}.pdf"
    try:
        os.replace(tmp, pdf)
    except PermissionError:
        pdf = OUT / f"{name}_{time.strftime('%m%d_%H%M')}.pdf"
        os.replace(tmp, pdf)
        print(f"WARNING: {name}.pdf is open elsewhere; wrote {pdf.name}")
    n_pdf = len(re.findall(rb"/Type\s*/Page[^s]", pdf.read_bytes()))
    for k, dv in enumerate(divs):
        f = OUT / "build" / f"{name}_{k + 1:02d}.html"
        f.write_text(head + dv + "</body></html>", encoding="utf-8")
        subprocess.run([EDGE, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=1.4", "--window-size=794,1123",
                        "--allow-file-access-from-files", f"--screenshot={OUT / 'pages' / f'{name}_{k + 1:02d}.png'}", f.as_uri()],
                       check=True, capture_output=True, timeout=120)
    print(f"{name}: {n} pages, pdf pages {n_pdf}, overflow px per page {over}, missing images {bad}")
    return over
