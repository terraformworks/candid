#!/usr/bin/env python3
"""deliver.py <job> [--out DIR]: stage 6. Export the picked variant with its checklist and handoff note.

Reads review/pick.json ({variant, round, who, at, why}). Copies that round's filmed site (judge/r<n>/<v>/site) to
delivery/site, reruns the checker on the export, adds handoff checks, and writes delivery/checklist.json and
delivery/HANDOFF.md. Deploys nothing: a deploy preview needs the owner's OK (SPEC.md, Rules).
"""
import datetime as dt, html.parser, json, os, re, shutil, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
job = os.path.abspath(os.path.expanduser(sys.argv[1]))
out = os.path.abspath(sys.argv[sys.argv.index("--out") + 1]) if "--out" in sys.argv else os.path.join(job, "delivery")
J = json.load(open(os.path.join(job, "job.json")))
pick = json.load(open(os.path.join(job, "review", "pick.json")))
v, rnd = pick["variant"], pick["round"]
src = os.path.join(job, "judge", f"r{rnd}", v, "site")
vdir = os.path.join(job, "variants", v)
if not os.path.isdir(src):
    sys.exit(f"no snapshot at {src}")

shutil.rmtree(os.path.join(out, "site"), ignore_errors=True)
shutil.copytree(src, os.path.join(out, "site"))
for f in ["ASSETS.md", "BUILD.md"]:
    if os.path.exists(os.path.join(vdir, f)):
        shutil.copy(os.path.join(vdir, f), os.path.join(out, f))
index = os.path.join(out, "site", "index.html")


class Scan(html.parser.HTMLParser):
    def __init__(self):
        super().__init__(); self.tags = []; self.title = ""; self._t = False
    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, dict(attrs))); self._t = tag == "title"
    def handle_data(self, d):
        if self._t: self.title += d
    def handle_endtag(self, tag):
        self._t = False


s = Scan(); s.feed(open(index, encoding="utf-8").read())
attr = lambda tag, key: [a.get(key) for t, a in s.tags if t == tag]
links = [h for h in attr("a", "href") if h]
metas = {a.get("name") or a.get("property"): a.get("content") for t, a in s.tags if t == "meta"}
imgs = [a for t, a in s.tags if t == "img"]
html_tag = next((a for t, a in s.tags if t == "html"), {})
assets = open(os.path.join(vdir, "ASSETS.md")).read() if os.path.exists(os.path.join(vdir, "ASSETS.md")) else ""
site_text = " ".join(open(os.path.join(dp, f), errors="ignore").read() for dp, _, fs in os.walk(os.path.join(out, "site")) for f in fs if f.endswith((".html", ".js", ".css")))
remote = sorted(set(re.findall(r"https?://([a-z0-9.-]+)/", site_text)) - {"www.w3.org"})
remote_loads = sorted({h for h in remote if re.search(r"(fonts|cdn|esm\.sh|unpkg|jsdelivr|fontshare|googleapis|gstatic)", h)})

handoff = {
    "title": {"pass": bool(s.title.strip()), "value": s.title.strip()},
    "description": {"pass": bool(metas.get("description")), "value": metas.get("description")},
    "viewport": {"pass": "viewport" in metas},
    "lang": {"pass": bool(html_tag.get("lang")), "value": html_tag.get("lang")},
    "img_alt": {"pass": all(i.get("alt") is not None for i in imgs), "images": len(imgs)},
    "links": {"pass": all(re.match(r"^(https://|mailto:|#)", h) for h in links), "external": sorted({h for h in links if h.startswith("http")}),
              "bad": [h for h in links if not re.match(r"^(https://|mailto:|#)", h)]},
    "assets_listed": {"pass": bool(assets) and all(h in assets for h in remote_loads), "remote_hosts": remote_loads,
                      "note": "every host the page loads from must appear in ASSETS.md"},
    "copy_claims": {"pass": None, "note": "a person checks every status and claim against copy.md"},
}
r = subprocess.run(["node", os.path.join(HERE, "check.mjs"), "file://" + index, os.path.join(out, "checks.json")], capture_output=True, text=True)
gates = json.load(open(os.path.join(out, "checks.json")))
checklist = {"job": J["id"], "variant": v, "label": next(x["label"] for x in J["variants"] if x["id"] == v), "round": rnd,
             "picked": pick, "at": dt.datetime.now().astimezone().isoformat(timespec="seconds"),
             "gates": {k: g.get("pass") for k, g in gates["gates"].items()}, "gates_retry": gates.get("retry", []),
             "handoff": handoff, "deploy": "not done: needs the owner's explicit OK"}
checklist["pass"] = bool(gates.get("pass")) and all(c["pass"] is not False for c in handoff.values())
json.dump(checklist, open(os.path.join(out, "checklist.json"), "w"), indent=1)

build = open(os.path.join(vdir, "BUILD.md")).read() if os.path.exists(os.path.join(vdir, "BUILD.md")) else ""
idea = next((p.strip() for p in re.split(r"\n\s*\n", re.sub(r"(?m)^#.*$", "", build)) if p.strip()), "")
unfinished = re.search(r"#+[^\n]*(unfinished|not done|open)[^\n]*\n(.*?)(?=\n#+ |\Z)", build, re.S | re.I)
failed = [k for k, ok in checklist["gates"].items() if not ok] + [k for k, c in handoff.items() if c["pass"] is False]
open(os.path.join(out, "HANDOFF.md"), "w").write(f"""# Handoff: {J['client']['name']}, {J['deliverable']['kind'].replace('-', ' ')}

{dt.date.today():%d %b %Y}. Candid job `{J['id']}`. Variant {checklist['label']} (built by {next(x['builder']['model'] for x in J['variants'] if x['id'] == v)}), judged round {rnd}. Picked by {pick.get('who')} on {pick.get('at')}: {pick.get('why', '')}

## What it is
{idea}

## How to run it
Static files, no build step. Open `site/index.html`, or serve the `site/` folder from any static host. It loads only what `ASSETS.md` lists.

## Checks
{'All checks pass.' if checklist['pass'] else 'Not passing: ' + ', '.join(failed) + '.'} Details in `checklist.json` and `checks.json`.
A person still checks every status and claim against the client's copy before anything goes live.

## Not done
- Deploying. A deploy preview needs the owner's explicit OK.
{('- From the builder: ' + unfinished.group(2).strip()[:1200]) if unfinished else ''}
""")
print(json.dumps({"out": out, "pass": checklist["pass"], "failed": failed, "remote": remote_loads}))
