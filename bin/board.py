#!/usr/bin/env python3
"""board.py <job> <outdir> [--round N]: the review board (stage 5) as one self-contained HTML page.

Every variant side by side at its best judged round (or round N): the idea, the checker's gates, each judge's
scores against the references, the score history across rounds, the top open fixes, and the filmed desktop and
phone sheets. Images are embedded, so the page works as a Conductor artifact (no network, no links) or opened
from disk. Picks and comments are recorded by the director in review/comments.jsonl and review/pick.json.
"""
import base64, glob, html, json, os, re, statistics, subprocess, sys, tempfile

job, outdir = os.path.abspath(os.path.expanduser(sys.argv[1])), sys.argv[2]
fixed = sys.argv[sys.argv.index("--round") + 1] if "--round" in sys.argv else None
J = json.load(open(os.path.join(job, "job.json")))
os.makedirs(outdir, exist_ok=True)
e = html.escape
KEYS = ["fit", "craft", "originality", "clarity", "mobile"]


def parse(path):
    raw = open(path).read().strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
    s = json.loads(raw)
    return json.loads(s) if isinstance(s, str) else s


def rounds(v):
    """[(round, dir, {judge: scores}, checks)] for every round this variant was judged in."""
    out = []
    for d in sorted(glob.glob(os.path.join(job, "judge", "r*", v)), key=lambda x: int(x.split("/r")[-1].split("/")[0])):
        n = int(d.split("/r")[-1].split("/")[0])
        judges = {}
        for f in glob.glob(os.path.join(d, "scores", "*.json")):
            if f.endswith(".prompt.json"):
                continue
            try:
                judges[os.path.basename(f)[:-5]] = parse(f)
            except Exception:
                pass
        judges = {k: s for k, s in judges.items() if "scores" in s}
        checks = json.load(open(os.path.join(d, "checks.json"))) if os.path.exists(os.path.join(d, "checks.json")) else {}
        if judges:
            out.append((n, d, judges, checks))
    return out


def mean(judges):
    return statistics.mean(statistics.mean(s["scores"][k] for k in KEYS) for s in judges.values())


def img(path, width):
    if not os.path.exists(path):
        return ""
    with tempfile.NamedTemporaryFile(suffix=".jpg") as t:
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", path, "-vf", f"scale={width}:-2", "-q:v", "5", t.name], check=True)
        return "data:image/jpeg;base64," + base64.b64encode(open(t.name, "rb").read()).decode()


def idea(v):
    p = os.path.join(job, "variants", v, "BUILD.md")
    if not os.path.exists(p):
        return ""
    body = re.sub(r"(?m)^#.*$", "", open(p).read())  # headings can sit right on top of a paragraph
    paras = [x.strip() for x in re.split(r"\n\s*\n", body) if x.strip()]
    if not paras:
        return ""
    text = re.sub(r"[*_`]", "", paras[0])
    if len(text) <= 700:
        return text
    cut = text[:700]
    end = cut.rfind(". ")
    return cut[: end + 1] if end > 300 else cut.rsplit(" ", 1)[0] + "…"


cards, picks = [], {}
for v in sorted(J["variants"], key=lambda x: x["label"]):
    rs = rounds(v["id"])
    if not rs:
        continue
    if fixed:
        best = next((r for r in rs if str(r[0]) == fixed), rs[-1])
    else:  # best round, not last: gates passing first, then mean score
        best = max(rs, key=lambda r: (bool(r[3].get("pass")), mean(r[2])))
    n, d, judges, checks = best
    picks[v["id"]] = n
    history = " → ".join(f"r{r[0]} {mean(r[2]):.1f}{'' if r[3].get('pass') else ' (gate failed)'}" for r in rs)
    gates = " ".join(f'<span class="g {"ok" if g.get("pass") else "no"}">{e(k)}</span>' for k, g in checks.get("gates", {}).items())
    fps = checks.get("gates", {}).get("fps", {})
    fps_note = f"{fps.get('min', '?')}–{fps.get('median', '?')} fps" + ("" if not fps.get("retry") else f" (machine busy, load {fps.get('load1')} on {fps.get('cpus')} cores: re-measure)")
    blocks = []
    for m, s in judges.items():
        sc = s["scores"]
        refmed = statistics.median([r["craft"] for r in s["reference_craft"]] or [0])
        cells = "".join(f"<td>{sc[k]:g}</td>" for k in KEYS)
        fixes = "".join(f"<li><b>{e(f['where'])}</b>: {e(f['what'])}</li>" for f in s["fixes"])
        blocks.append(f"""<table><tr><th>judge</th><th>fit</th><th>craft</th><th>orig.</th><th>clarity</th><th>mobile</th><th>refs' craft</th></tr>
<tr><td>{e(m)}</td>{cells}<td>{refmed:g}</td></tr></table>
<p class="read">First screen reads as: “{e(s['first_screen_read'])}”</p><p class="verdict">{e(s['verdict'])}</p>
<details><summary>What the judge would still fix</summary><ol>{fixes}</ol></details>""")
    cards.append(f"""<section class="card">
<header><h2>{e(v['label'])}</h2><span class="meta">{e(v.get('direction') or '')} · built by {e(v['builder']['model'])} · shown at round {n} · {e(history)}</span></header>
<p class="idea">{e(idea(v['id']))}</p>
<div class="gates">{gates} <span class="meta">{e(fps_note)}</span></div>
{''.join(blocks)}
<h3>Desktop, top to bottom</h3><img src="{img(os.path.join(d, 'sheet-desktop.jpg'), 1400)}" alt="{e(v['label'])} desktop frames">
<h3>Phone, top to bottom</h3><img src="{img(os.path.join(d, 'sheet-phone.jpg'), 1400)}" alt="{e(v['label'])} phone frames">
</section>""")

page = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="conductor-embed-aspect" content="4:3"><title>Candid · {e(J['id'])}</title>
<style>
body{{margin:0;font-family:var(--font-sans,system-ui,-apple-system,sans-serif)}} main{{max-width:1500px;margin:0 auto;padding:20px 24px 60px}}
h1{{font-size:18px;margin:0 0 4px}} .sub{{color:var(--muted-foreground,#8a877f);margin:0 0 18px;font-size:13px;max-width:110ch}}
.card{{border:1px solid var(--border,#d9d6cf);border-radius:var(--radius,8px);padding:16px 18px;margin:0 0 22px;background:var(--card,transparent)}}
.card header{{display:flex;gap:12px;align-items:baseline;flex-wrap:wrap}} h2{{margin:0;font-size:22px}} h3{{font-size:12px;color:var(--muted-foreground,#8a877f);font-weight:500;margin:16px 0 6px}}
.meta{{color:var(--muted-foreground,#8a877f);font-size:13px}} .idea{{font-size:14px;line-height:1.5;max-width:90ch}}
.g{{display:inline-block;font-size:11px;padding:1px 7px;border-radius:4px;margin:0 4px 4px 0}} .g.ok{{background:color-mix(in oklab,var(--success,#2f9e5b) 18%,transparent)}} .g.no{{background:color-mix(in oklab,var(--destructive,#d0453a) 22%,transparent)}}
table{{border-collapse:collapse;font-size:13px;margin:10px 0 4px}} th,td{{padding:3px 10px;border-bottom:1px solid var(--border,#d9d6cf);text-align:left;font-variant-numeric:tabular-nums}} th{{color:var(--muted-foreground,#8a877f);font-weight:500}}
.read,.verdict{{font-size:13px;margin:4px 0}} .verdict{{color:var(--muted-foreground,#8a877f)}} details{{font-size:13px;margin:4px 0 8px}} li{{margin:3px 0}}
img{{display:block;width:100%;border-radius:4px;border:1px solid var(--border,#d9d6cf)}}
</style></head><body><main>
<h1>{e(J['client']['name'])}: {e(J['deliverable']['kind'].replace('-', ' '))}, {len(cards)} variants</h1>
<p class="sub">Candid job {e(J['id'])}. Each variant was built by a different model and judged only by a model from another family, from filmed frames, next to {len(J['references']['shortlist'])} award-level reference sites scored in the same call. Each shows its best round. Judges score on different scales, so compare a variant with the references' craft in its own row, not with another variant judged by someone else. Models filter; a person picks.</p>
{''.join(cards)}
</main></body></html>"""
out = os.path.join(outdir, "index.html")
open(out, "w").write(page)
json.dump(picks, open(os.path.join(outdir, "rounds.json"), "w"))
print(out, round(len(page) / 1e6, 2), "MB", "rounds shown:", picks)
