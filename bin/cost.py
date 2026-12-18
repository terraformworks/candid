#!/usr/bin/env python3
"""cost.py <job>: the job's costed record from ledger.jsonl: agent-hours, wall-clock, tokens, spend.

usd is real spend beyond subscription plans (needs Arnav's OK; should be 0).
notional_usd is what the same runs would cost at API prices, where the CLI reports it (claude does). It is a
pricing input, not money spent.
"""
import collections, datetime as dt, json, os, sys

job = os.path.abspath(os.path.expanduser(sys.argv[1]))
raw = [json.loads(l) for l in open(os.path.join(job, "ledger.jsonl")) if l.strip()]
lines = [l for l in raw if l.get("event") != "start"]
ended = {l["log"] for l in lines}
lost = [l for l in raw if l.get("event") == "start" and l["log"] not in ended]
by = collections.defaultdict(lambda: {"runs": 0, "minutes": 0.0, "tokens": 0, "usd": 0.0, "notional_usd": 0.0, "failed": 0})
for l in lines:
    k = (l["stage"].split("-")[0], l["role"], l["model"])
    b = by[k]; b["runs"] += 1; b["minutes"] += l.get("minutes") or 0; b["tokens"] += l.get("tokens") or 0
    b["usd"] += l.get("usd") or 0; b["notional_usd"] += l.get("notional_usd") or 0; b["failed"] += l.get("exit") != 0
t = lambda s: dt.datetime.fromisoformat(s)
wall = (max(t(l["end"]) for l in lines) - min(t(l["start"]) for l in lines)).total_seconds() / 3600
tot = {k: sum(b[k] for b in by.values()) for k in ["runs", "minutes", "tokens", "usd", "notional_usd", "failed"]}
print(f"{'stage':<8}{'role':<9}{'model':<24}{'runs':>5}{'agent-h':>9}{'tokens':>12}{'usd':>7}{'notional':>10}")
for (s, r, m), b in sorted(by.items()):
    print(f"{s:<8}{r:<9}{m:<24}{b['runs']:>5}{b['minutes'] / 60:>9.2f}{b['tokens']:>12,}{b['usd']:>7.2f}{b['notional_usd']:>10.2f}")
print(f"{'total':<41}{tot['runs']:>5}{tot['minutes'] / 60:>9.2f}{tot['tokens']:>12,}{tot['usd']:>7.2f}{tot['notional_usd']:>10.2f}")
print(f"wall-clock {wall:.2f} h · failed runs {tot['failed']} · interrupted runs with no end line {len(lost)}")
print("tokens: new input + output; cache reads are left out. notional = API price the claude CLI reports; usd = real spend")
json.dump({"agent_hours": round(tot["minutes"] / 60, 2), "wall_hours": round(wall, 2), "tokens": tot["tokens"], "usd": tot["usd"],
           "notional_usd": round(tot["notional_usd"], 2), "runs": tot["runs"], "failed": tot["failed"], "interrupted": len(lost)},
          open(os.path.join(job, "cost.json"), "w"), indent=1)
