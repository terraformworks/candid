#!/usr/bin/env python3
"""judge.py: stage 4 of a Candid job.

  judge.py film  <job> <round>            film every variant (desktop + phone), run the checker, make sheets
  judge.py score <job> <round> [--only a,b] run every judge on every variant it may judge (never its own family)
  judge.py sum   <job> <round>            merge scores and gates into judge/r<n>/summary.json and print the table

Judges see neutral labels (job.json variants[].label), never builder names. See docs/job-folder.md.
"""
import concurrent.futures as cf, json, os, shutil, statistics, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
RUN = os.path.join(HERE, "candid-run")

SCHEMA = {
    "type": "object", "additionalProperties": False,
    "required": ["first_screen_read", "scores", "reference_craft", "fixes", "verdict"],
    "properties": {
        "first_screen_read": {"type": "string"},
        "scores": {"type": "object", "additionalProperties": False,
                   "required": ["fit", "craft", "originality", "clarity", "mobile"],
                   "properties": {k: {"type": "number", "minimum": 0, "maximum": 10}
                                  for k in ["fit", "craft", "originality", "clarity", "mobile"]}},
        "reference_craft": {"type": "array", "items": {"type": "object", "additionalProperties": False,
                            "required": ["slug", "craft"],
                            "properties": {"slug": {"type": "string"}, "craft": {"type": "number"}}}},
        "fixes": {"type": "array", "maxItems": 5, "items": {"type": "object", "additionalProperties": False,
                  "required": ["where", "what", "fix"],
                  "properties": {"where": {"type": "string"}, "what": {"type": "string"}, "fix": {"type": "string"}}}},
        "verdict": {"type": "string"},
    },
}

PROMPT = """You are an independent judge in Candid, an agent-run production studio. You did not build this page. Judge it the way a demanding creative director would, from screenshots.

THE BRIEF (what the client asked for):
{brief}

WHAT YOU ARE LOOKING AT:
- Variant {label} of the client's company landing page, filmed one screen at a time from top to bottom.
  Desktop (1440x900) frames tiled in reading order: {desk_sheet}
  Phone (390x844) frames tiled in reading order: {phone_sheet}
  Full-size desktop frames, for type and detail: {frames}
- The craft bar: award-level reference sites the client admires, frames tiled, one row of three frames per site, in this order: {ref_slugs}. Sheet: {ref_sheet}
  The references show the level of CRAFT and the FEELING wanted. They are NOT a look to copy; resemblance to a reference is a fault.

Motion can't be seen in still frames. Judge what the frames show and say when a judgement depends on motion.

SCORE 0-10 (10 = would win a site of the day award; 7 = good professional work; 5 = template-level):
- fit: does it give the FEELING in the brief (not the references' look)?
- craft: type, spacing, rhythm, composition, detail, finish. Score the references' craft on the same scale in reference_craft, so the client can see the gap.
- originality: would a visitor think of one of the references, or of a generic AI-made page? Penalise every item on the brief's never-list you can see.
- clarity: from the first screen, does a visitor know what this company is? Is there one clear next action?
- mobile: is the phone version designed, or merely shrunk? Any overflow, cramped or broken parts?

first_screen_read: in one sentence, what a first-time visitor would say this company is after the first screen.
fixes: the five changes that would raise the scores most, most important first. Each names where (desktop or phone, and which frame), what is wrong, and the fix, concretely enough for the builder to act on.
verdict: one honest sentence.

Be strict and specific. Do not modify any files."""


def load(job):
    return json.load(open(os.path.join(job, "job.json")))


def sh(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, **kw)


def film(job, rnd, only=None):
    J = load(job)
    def one(v):
        d = os.path.join(job, "judge", f"r{rnd}", v["id"])
        os.makedirs(d, exist_ok=True)
        # snapshot the site as filmed: builders edit in place, and the best round may not be the last
        shutil.rmtree(os.path.join(d, "site"), ignore_errors=True)
        shutil.copytree(os.path.join(job, "variants", v["id"], "site"), os.path.join(d, "site"))
        url = "file://" + os.path.join(d, "site", "index.html")
        out = []
        for dev in ["desktop", "phone"]:
            r = sh(["node", os.path.join(HERE, "film.mjs"), url, os.path.join(d, dev), "--device", dev])
            out.append(r.stdout.strip() or r.stderr.strip()[-200:])
            frames = sorted(os.path.join(d, dev, f) for f in os.listdir(os.path.join(d, dev)) if f.endswith(".jpg"))
            if frames:
                cols, w = (4, 480) if dev == "desktop" else (6, 260)
                sh(["bash", os.path.join(HERE, "sheet.sh"), os.path.join(d, f"sheet-{dev}.jpg"), str(cols), str(w)] + frames)
        r = sh(["node", os.path.join(HERE, "check.mjs"), url, os.path.join(d, "checks.json")])
        out.append(r.stdout.strip() or r.stderr.strip()[-200:])
        return v["id"], out
    todo = [v for v in J["variants"] if not only or v["id"] in only]
    with cf.ThreadPoolExecutor(3) as ex:
        for vid, out in ex.map(one, todo):
            print(vid, *out, sep="\n  ")


def score(job, rnd, only=None):
    J = load(job)
    brief = open(os.path.join(job, "brief.md")).read()
    slugs = J["references"]["shortlist"]
    schema_path = os.path.join(job, "judge", "schema.json")
    json.dump(SCHEMA, open(schema_path, "w"), indent=1)
    jobs = []
    for v in J["variants"]:
        if only and v["id"] not in only:
            continue
        d = os.path.join(job, "judge", f"r{rnd}", v["id"])
        frames = sorted(os.path.join(d, "desktop", f) for f in os.listdir(os.path.join(d, "desktop")) if f.endswith(".jpg"))
        pick = frames[:: max(1, len(frames) // 4)][:4]
        for jd in J["judges"]:
            if jd["family"] == v["builder"]["family"]:
                continue  # a judge never grades its own family's work
            imgs = [os.path.join(d, "sheet-desktop.jpg"), os.path.join(d, "sheet-phone.jpg"), os.path.join(job, "refs", "sheet.jpg")] + pick
            if jd["cli"] == "codex":
                names = ["image 1", "image 2", "image 3", ", ".join(f"image {i + 4}" for i in range(len(pick)))]
            else:
                names = imgs[:3] + [", ".join(pick)]
            prompt = PROMPT.format(brief=brief, label=v["label"], desk_sheet=names[0], phone_sheet=names[1],
                                   ref_sheet=names[2], frames=names[3], ref_slugs=", ".join(slugs))
            if jd["cli"] != "codex":
                prompt += "\nOpen each image file listed above and look at it before you score."
            sd = os.path.join(d, "scores"); os.makedirs(sd, exist_ok=True)
            pf = os.path.join(sd, f"{jd['model']}.prompt.md"); open(pf, "w").write(prompt)
            cmd = [RUN, "--job", job, "--stage", f"judge-r{rnd}", "--role", "judge", "--variant", v["id"],
                   "--cli", jd["cli"], "--model", jd["model"], "--effort", jd.get("effort", "high"),
                   "--prompt", pf, "--cwd", sd, "--schema", schema_path, "--sandbox", "read-only",
                   "--out", os.path.join(sd, f"{jd['model']}.json"), "--timeout", "1500"]
            if jd["cli"] == "codex":
                for i in imgs:
                    cmd += ["--image", i]
            else:
                cmd += ["--add-dir", d, "--add-dir", os.path.join(job, "refs")]
            jobs.append((v["id"], jd["model"], cmd))
    with cf.ThreadPoolExecutor(4) as ex:
        for (vid, model, _), r in zip(jobs, ex.map(lambda x: sh(x[2]), jobs)):
            print(vid, model, "exit", r.returncode, r.stdout.strip()[-160:])


def summary(job, rnd):
    J = load(job); bar = J["bar"]; rows = []
    for v in J["variants"]:
        d = os.path.join(job, "judge", f"r{rnd}", v["id"])
        checks = json.load(open(os.path.join(d, "checks.json"))) if os.path.exists(os.path.join(d, "checks.json")) else {}
        judges = {}
        sd = os.path.join(d, "scores")
        for f in sorted(os.listdir(sd)) if os.path.isdir(sd) else []:
            if f.endswith(".json") and not f.endswith("prompt.json"):
                try:
                    raw = open(os.path.join(sd, f)).read().strip()
                    raw = raw.removeprefix("```json").removeprefix("```").removesuffix("```").strip()
                    s = json.loads(raw)
                    if isinstance(s, str):
                        s = json.loads(s.strip().removeprefix("```json").removeprefix("```").removesuffix("```"))
                    judges[f[:-5]] = s
                except Exception as e:
                    judges[f[:-5]] = {"error": str(e)}
        ok = bool(judges)
        for s in judges.values():
            if "scores" not in s:
                ok = False; continue
            sc = s["scores"]; refmed = statistics.median([r["craft"] for r in s["reference_craft"]] or [10])
            s["reference_median"] = refmed
            if sc["fit"] < bar["fit"] or sc["craft"] < refmed - bar["craft_gap"] or min(sc.values()) < bar["floor"]:
                ok = False
        rows.append({"variant": v["id"], "label": v["label"], "builder": v["builder"]["model"], "direction": v.get("direction"),
                     "gates": {k: g.get("pass") for k, g in checks.get("gates", {}).items()}, "gates_pass": checks.get("pass"),
                     "judges": judges, "meets_bar": ok and bool(checks.get("pass"))})
    out = os.path.join(job, "judge", f"r{rnd}", "summary.json")
    json.dump(rows, open(out, "w"), indent=1)
    for r in rows:
        print(f"{r['variant']} {r['label']} {r['builder']:<22} gates={'pass' if r['gates_pass'] else r['gates']} bar={'MET' if r['meets_bar'] else 'no'}")
        for m, s in r["judges"].items():
            if "scores" in s:
                print(f"   {m:<22} {s['scores']}  refs median {s['reference_median']}")
            else:
                print(f"   {m:<22} {s}")


if __name__ == "__main__":
    cmd, job, rnd = sys.argv[1], os.path.abspath(os.path.expanduser(sys.argv[2])), sys.argv[3]
    only = sys.argv[sys.argv.index("--only") + 1].split(",") if "--only" in sys.argv else None
    {"film": lambda: film(job, rnd, only), "score": lambda: score(job, rnd, only), "sum": lambda: summary(job, rnd)}[cmd]()
