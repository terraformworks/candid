#!/usr/bin/env python3
"""board.py <job> <round> <outdir>: the review board (stage 5) as one self-contained HTML page.

Every variant side by side: the idea, the checker's gates, each judge's scores against the references,
the top fixes, and the filmed desktop and phone sheets. Images are embedded, so the page works as a
Conductor artifact (no network, no links) or opened from disk. Picks and comments are recorded by the
director in review/comments.jsonl and review/pick.json.
"""
import base64, html, json, os, re, subprocess, sys, tempfile

job, rnd, outdir = os.path.abspath(os.path.expanduser(sys.argv[1])), sys.argv[2], sys.argv[3]
J = json.load(open(os.path.join(job, "job.json")))
rows = json.load(open(os.path.join(job, "judge", f"r{rnd}", "summary.json")))
os.makedirs(outdir, exist_ok=True)
e = html.escape


def img(path, width):
    """Downscale to keep the page small, return a data URL."""
    if not os.path.exists(path):
        return ""
    with tempfile.NamedTemporaryFile(suffix=".jpg") as t:
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", path, "-vf", f"scale={width}:-2", "-q:v", "5", t.name], check=True)
        return "data:image/jpeg;base64," + base64.b64encode(open(t.name, "rb").read()).decode()


def idea(v):
    p = os.path.join(job, "variants", v, "BUILD.md")
    if not os.path.exists(p):
        return "(no BUILD.md)"
    paras = [x.strip() for x in re.split(r"\n\s*\n", open(p).read()) if x.strip() and not x.strip().startswith("#")]
    return paras[0][:700] if paras else ""


rows.sort(key=lambda r: r["label"])
cards = []
for r in rows:
    d = os.path.join(job, "judge", f"r{rnd}", r["variant"])
    gates = " ".join(f'<span class="g {"ok" if ok else "no"}">{e(k)}</span>' for k, ok in r["gates"].items())
    judges = []
    for m, s in r["judges"].items():
        if "scores" not in s:
            judges.append(f"<p class='err'>{e(m)}: no score ({e(str(s)[:120])})</p>"); continue
        sc = s["scores"]
        cells = "".join(f"<td>{sc[k]:g}</td>" for k in ["fit", "craft", "originality", "clarity", "mobile"])
        fixes = "".join(f"<li><b>{e(f['where'])}</b> {e(f['what'])} <i>Fix:</i> {e(f['fix'])}</li>" for f in s["fixes"])
        judges.append(f"""<table><tr><th>judge</th><th>fit</th><th>craft</th><th>orig.</th><th>clarity</th><th>mobile</th><th>refs' craft</th></tr>
<tr><td>{e(m)}</td>{cells}<td>{s.get('reference_median', '')}</td></tr></table>
<p class="read">First screen reads as: “{e(s['first_screen_read'])}”</p><p class="verdict">{e(s['verdict'])}</p>
<details><summary>Top fixes</summary><ol>{fixes}</ol></details>""")
    cards.append(f"""<section class="card">
<header><h2>{e(r['label'])}</h2><span class="meta">{e(r.get('direction') or '')} · built by {e(r['builder'])} · {'meets the bar' if r['meets_bar'] else 'below the bar'}</span></header>
<p class="idea">{e(idea(r['variant']))}</p>
<div class="gates">{gates}</div>
{''.join(judges)}
<h3>Desktop, top to bottom</h3><img src="{img(os.path.join(d, 'sheet-desktop.jpg'), 1400)}" alt="{e(r['label'])} desktop frames">
<h3>Phone, top to bottom</h3><img src="{img(os.path.join(d, 'sheet-phone.jpg'), 1400)}" alt="{e(r['label'])} phone frames">
</section>""")

page = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="conductor-embed-aspect" content="4:3"><title>Candid · {e(J['id'])} · round {e(rnd)}</title>
<style>
body{{margin:0}} main{{max-width:1500px;margin:0 auto;padding:20px 24px 60px}}
h1{{font-size:18px;margin:0 0 4px}} .sub{{color:var(--muted-foreground);margin:0 0 18px;font-size:13px}}
.card{{border:1px solid var(--border);border-radius:var(--radius);padding:16px 18px;margin:0 0 22px;background:var(--card)}}
.card header{{display:flex;gap:12px;align-items:baseline;flex-wrap:wrap}} h2{{margin:0;font-size:22px}} h3{{font-size:12px;color:var(--muted-foreground);font-weight:500;margin:16px 0 6px}}
.meta{{color:var(--muted-foreground);font-size:13px}} .idea{{font-size:14px;line-height:1.5;max-width:90ch}}
.g{{display:inline-block;font-size:11px;padding:1px 7px;border-radius:4px;margin:0 4px 4px 0}} .g.ok{{background:color-mix(in oklab,var(--success) 18%,transparent)}} .g.no{{background:color-mix(in oklab,var(--destructive) 22%,transparent)}}
table{{border-collapse:collapse;font-size:13px;margin:10px 0 4px}} th,td{{padding:3px 10px;border-bottom:1px solid var(--border);text-align:left;font-variant-numeric:tabular-nums}} th{{color:var(--muted-foreground);font-weight:500}}
.read,.verdict{{font-size:13px;margin:4px 0}} .verdict{{color:var(--muted-foreground)}} details{{font-size:13px;margin:4px 0 8px}} li{{margin:3px 0}}
img{{display:block;width:100%;border-radius:4px;border:1px solid var(--border)}} .err{{color:var(--destructive);font-size:12px}}
</style></head><body><main>
<h1>{e(J['client']['name'])}: {e(J['deliverable']['kind'])} · round {e(rnd)}</h1>
<p class="sub">Candid job {e(J['id'])}. Each variant was judged only by model families that did not build it, from frames, next to {len(J['references']['shortlist'])} reference sites. Models filter; you pick. Reply in chat with a pick and any comments.</p>
{''.join(cards)}
</main></body></html>"""
out = os.path.join(outdir, "index.html")
open(out, "w").write(page)
print(out, round(len(page) / 1e6, 2), "MB")
