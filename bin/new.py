#!/usr/bin/env python3
"""new.py: stage 0, intake. Create a job folder, job.json and one builder prompt per variant.

  new.py --client "Acme" --brief brief.md [--copy copy.md] [--feeling "..."] \
         --variant "codex:gpt-6.3-astra:LIGHT. Optics as the material..." \
         --variant "claude:claude-opus-5-5:SIGNAL. ..." \
         --variant "claude:claude-fable-5-2:MECHANISM. ..." \
         [--judge codex:gpt-6.3-astra --judge claude:claude-opus-5-5] [--refs-from DIR] [--id 2026-12-18-acme]

Each --variant is cli:model:direction. Variants are shown to judges under shuffled labels V1, V2...
--refs-from copies an existing refs/ folder (shortlist.json, <slug>/frames, sheets, score.json) from another job.
Prints the job folder. Nothing runs yet: next is build.py.
"""
import argparse, datetime as dt, json, os, random, re, shutil

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
FAMILY = lambda cli, model: "openai" if cli == "codex" or "gpt" in model else "anthropic" if cli == "claude" or "claude" in model else "google"

p = argparse.ArgumentParser()
p.add_argument("--client", required=True)
p.add_argument("--internal", action="store_true")
p.add_argument("--brief", required=True)
p.add_argument("--copy")
p.add_argument("--feeling", default="")
p.add_argument("--variant", action="append", required=True)
p.add_argument("--judge", action="append", default=[])
p.add_argument("--refs-from")
p.add_argument("--id")
p.add_argument("--package", default="landing-page")
p.add_argument("--skills", default="~/.tfw-skills/personal/scroll-choreography/SKILL.md (techniques for scroll-driven motion)")
a = p.parse_args()

specs = [spec.split(":", 2) for spec in a.variant]
judges = [{"cli": c, "model": m, "family": FAMILY(c, m), "effort": "high"} for c, m in (j.split(":", 1) for j in a.judge)] or \
         [{"cli": "codex", "model": "gpt-6.3-astra", "family": "openai", "effort": "high"},
          {"cli": "claude", "model": "claude-opus-5-5", "family": "anthropic", "effort": "high"}]
uncovered = [cli + ":" + model for cli, model, _ in specs if all(j["family"] == FAMILY(cli, model) for j in judges)]
if uncovered:
    raise SystemExit(f"no judge from another family for {uncovered}: add a --judge")

home = os.path.expanduser(os.environ.get("CANDID_HOME", "~/.candid"))
jid = a.id or f"{dt.date.today():%Y-%m-%d}-{re.sub(r'[^a-z0-9]+', '-', a.client.lower()).strip('-')}"
job = os.path.join(home, "jobs", jid)
if os.path.exists(os.path.join(job, "job.json")):
    raise SystemExit(f"job exists: {job}")
os.makedirs(os.path.join(job, "review"), exist_ok=True)
shutil.copy(a.brief, os.path.join(job, "brief.md"))
shutil.copy(a.copy, os.path.join(job, "copy.md")) if a.copy else open(os.path.join(job, "copy.md"), "w").write("# Copy\n\nNo copy supplied. Write placeholder copy and mark every line PLACEHOLDER.\n")
if a.refs_from:
    shutil.copytree(a.refs_from, os.path.join(job, "refs"))
shortlist = [r["slug"] for r in json.load(open(os.path.join(job, "refs", "shortlist.json")))] if os.path.exists(os.path.join(job, "refs", "shortlist.json")) else []

ids = "abcdefgh"
labels = [f"V{i + 1}" for i in range(len(a.variant))]
random.shuffle(labels)
variants = []
for i, (cli, model, direction) in enumerate(specs):
    variants.append({"id": ids[i], "label": labels[i], "direction": direction.split(".")[0].strip()[:40],
                     "builder": {"cli": cli, "model": model, "family": FAMILY(cli, model), "effort": "high"}})
    vdir = os.path.join(job, "variants", ids[i])
    os.makedirs(os.path.join(vdir, "site"), exist_ok=True)
    tpl = open(os.path.join(ROOT, "prompts", "builder.md")).read()
    open(os.path.join(vdir, "PROMPT.md"), "w").write(tpl.format(
        deliverable="a " + a.package.replace("-", " "), client=a.client, vdir=vdir, job=job, direction=direction,
        skills=a.skills, candid=ROOT))
J = {"id": jid, "created": dt.datetime.now().astimezone().isoformat(timespec="seconds"),
     "client": {"name": a.client, "internal": a.internal}, "package": a.package,
     "deliverable": {"kind": a.package, "pages": 1, "widths": [320, 390, 768, 1280, 1440]},
     "feeling": a.feeling, "references": {"shortlist": shortlist}, "variants": variants, "judges": judges,
     "bar": {"fit": 8, "craft_gap": 1, "floor": 7, "rounds": 3}, "budget": {"usd": 0, "approved_by": None}, "status": "build"}
json.dump(J, open(os.path.join(job, "job.json"), "w"), indent=1)
print(job)
