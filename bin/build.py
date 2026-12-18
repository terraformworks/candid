#!/usr/bin/env python3
"""build.py <job> [--only a,b]: stage 3, the dispatcher. Start every variant's builder in parallel.

Each builder runs through candid-run with its own PROMPT.md and folder (docs/job-folder.md). Before starting, it
checks the Antigravity quota for agy builders and refuses to start one whose pool is empty (job 1 lost a run to a
429 mid-edit). Codex and claude have no quota command, so they start and their errors land in the log.
"""
import concurrent.futures as cf, json, os, re, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
job = os.path.abspath(os.path.expanduser(sys.argv[1]))
only = sys.argv[sys.argv.index("--only") + 1].split(",") if "--only" in sys.argv else None
J = json.load(open(os.path.join(job, "job.json")))


def agy_left():
    """{'gemini': pct, 'claude_gpt': pct} weekly remaining, or {} when agy is missing."""
    try:
        out = subprocess.run(["agy", "usage"], capture_output=True, text=True, timeout=60).stdout
    except Exception:
        return {}
    left = {}
    for line in out.splitlines():
        m = re.match(r"(Gemini Models|Claude and GPT models)\s+Weekly Limit Remaining\s+(\d+)%", line)
        if m:
            left["gemini" if m.group(1).startswith("Gemini") else "claude_gpt"] = int(m.group(2))
    return left


def can_start(b, left):
    if b["cli"] != "agy" or not left:
        return True, ""
    pool = "gemini" if "gemini" in b["model"] else "claude_gpt"
    return left.get(pool, 100) > 0, f"agy {pool} weekly quota at {left.get(pool)}%"


def run(v):
    b = v["builder"]
    cmd = [os.path.join(HERE, "candid-run"), "--job", job, "--stage", "build", "--role", "builder", "--variant", v["id"],
           "--cli", b["cli"], "--model", b["model"], "--effort", b.get("effort", "high"),
           "--prompt", f"variants/{v['id']}/PROMPT.md", "--cwd", f"variants/{v['id']}", "--timeout", "5400"]
    if b["cli"] != "codex":
        cmd += ["--add-dir", job, "--add-dir", os.path.expanduser("~/.tfw-skills/personal")]
    r = subprocess.run(cmd, capture_output=True, text=True)
    return v["id"], r.returncode, r.stdout.strip()[-240:]


left = agy_left()
todo = []
for v in J["variants"]:
    if only and v["id"] not in only:
        continue
    ok, why = can_start(v["builder"], left)
    if ok:
        todo.append(v)
    else:
        print(v["id"], "NOT STARTED:", why)
with cf.ThreadPoolExecutor(max(1, len(todo))) as ex:
    for vid, code, out in ex.map(run, todo):
        print(vid, "exit", code, out)
