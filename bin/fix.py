#!/usr/bin/env python3
"""fix.py <job> <round> [--only a,b] [--note "text for the builder"]: send each variant's judged fixes back to its own builder (same CLI and model).

The builder sees its filmed frames, the gates that failed and every judge's top fixes. It applies the ones it can
confirm in the frames, refuses the rest with a reason, and logs both in FIXES.md. Runs all builders in parallel.
"""
import concurrent.futures as cf, json, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
job, rnd = os.path.abspath(os.path.expanduser(sys.argv[1])), sys.argv[2]
only = sys.argv[sys.argv.index("--only") + 1].split(",") if "--only" in sys.argv else None
note = sys.argv[sys.argv.index("--note") + 1] if "--note" in sys.argv else ""
J = json.load(open(os.path.join(job, "job.json")))
rows = {r["variant"]: r for r in json.load(open(os.path.join(job, "judge", f"r{rnd}", "summary.json")))}

TEMPLATE = """You built variant {label} of a company landing page in {vdir}. It has now been filmed and judged (round {rnd}) by a model from a different family. You are fixing your own variant. Work only in {vdir}. No git, no deploys, no spending.

Look at your page as it was filmed (read these images):
- desktop, top to bottom: {d}/sheet-desktop.jpg (full-size frames in {d}/desktop/)
- phone, top to bottom: {d}/sheet-phone.jpg (full-size frames in {d}/phone/)
Checker gates that FAILED (these must pass): {failed}
Details: {d}/checks.json

The judges' scores (0-10) and their top fixes:
{judged}

The reference craft bar is still {job}/refs/sheet.jpg; the brief is {job}/brief.md.

Do this:
1. For each fix, check it against the frames. Apply it if you can confirm the problem. If you think the judge is wrong, refuse it and say why. Judges are noisy and can push you in either direction.
2. Make every failed gate pass.
3. Keep what already works. Don't restart the page.
4. Append a "Round {rnd}" section to {vdir}/FIXES.md: each fix, done or refused, one line each. Update BUILD.md if the idea changed.

Reply with one paragraph: what you changed."""

def judged_text(r):
    out = []
    for m, s in r["judges"].items():
        if "scores" not in s:
            continue
        out.append(f"Judge {m}: {json.dumps(s['scores'])}; reference sites' craft median {s.get('reference_median')}. Verdict: {s['verdict']}")
        out += [f"  {i + 1}. [{f['where']}] {f['what']} -> {f['fix']}" for i, f in enumerate(s["fixes"])]
    return "\n".join(out)

def run(v):
    r = rows[v["id"]]
    vdir = os.path.join(job, "variants", v["id"])
    d = os.path.join(job, "judge", f"r{rnd}", v["id"])
    failed = [k for k, ok in r["gates"].items() if not ok] or ["none"]
    prompt = TEMPLATE.format(label=v["label"], vdir=vdir, rnd=rnd, d=d, job=job, failed=", ".join(failed), judged=judged_text(r))
    if note:
        prompt += "\n\nNote from the director: " + note
    pf = os.path.join(vdir, f"PROMPT-fix-r{rnd}.md"); open(pf, "w").write(prompt)
    b = v["builder"]
    cmd = [os.path.join(HERE, "candid-run"), "--job", job, "--stage", f"fix-r{rnd}", "--role", "builder", "--variant", v["id"],
           "--cli", b["cli"], "--model", b["model"], "--effort", b.get("effort", "high"), "--prompt", pf, "--cwd", vdir, "--timeout", "3600"]
    if b["cli"] != "codex":
        cmd += ["--add-dir", job, "--add-dir", os.path.expanduser("~/.tfw-skills/personal")]
    r = subprocess.run(cmd, capture_output=True, text=True)
    return v["id"], r.returncode, r.stdout.strip()[-300:]

todo = [v for v in J["variants"] if (not only or v["id"] in only) and v["id"] in rows]
with cf.ThreadPoolExecutor(len(todo) or 1) as ex:
    for vid, code, out in ex.map(run, todo):
        print(vid, "exit", code, out)
