#!/usr/bin/env python3
"""loop.py <job> [--from N]: stage 4 end to end. Film, check, judge and fix every variant until it meets the bar or
the round limit (job.json bar.rounds) is reached, then write the review board.

A variant that meets the bar stops early. A variant whose fps gate could not be trusted (machine busy) is re-filmed
once before its scores count. The board shows each variant at its best round, not its last.
"""
import json, os, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
job = os.path.abspath(os.path.expanduser(sys.argv[1]))
start = int(sys.argv[sys.argv.index("--from") + 1]) if "--from" in sys.argv else 1
J = json.load(open(os.path.join(job, "job.json")))
limit = J["bar"].get("rounds", 3)
py = lambda *a: subprocess.run([sys.executable, os.path.join(HERE, a[0]), *a[1:]], check=False)

open_ids = [v["id"] for v in J["variants"]]
for rnd in range(start, limit + 1):
    if not open_ids:
        break
    only = ",".join(open_ids)
    print(f"== round {rnd}: {only}", flush=True)
    py("judge.py", "film", job, str(rnd), "--only", only)
    for v in list(open_ids):  # one re-film if the machine was too busy to trust fps
        c = json.load(open(os.path.join(job, "judge", f"r{rnd}", v, "checks.json")))
        if c.get("retry"):
            time.sleep(120)
            py("judge.py", "film", job, str(rnd), "--only", v)
    py("judge.py", "score", job, str(rnd), "--only", only)
    py("judge.py", "sum", job, str(rnd))
    rows = {r["variant"]: r for r in json.load(open(os.path.join(job, "judge", f"r{rnd}", "summary.json")))}
    open_ids = [v for v in open_ids if not rows.get(v, {}).get("meets_bar")]
    if rnd < limit and open_ids:
        py("fix.py", job, str(rnd), "--only", ",".join(open_ids))

py("board.py", job, os.path.join(job, "review"))
py("cost.py", job)
