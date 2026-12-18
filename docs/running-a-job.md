# Running a job by hand

18 Dec 2026, Claude Opus 5.5. These are the commands job 1 used. The studio app will run the same steps; until then a director runs them. Install once: `npm install` in this repo. Needs Chrome, ffmpeg, Python 3 and the agent CLIs you name in `job.json`.

```sh
J=~/.candid/jobs/<job-id>          # see docs/job-folder.md

# 0  Intake: write job.json (schema/job.schema.json), brief.md and copy.md by hand for now.
# 1  References: put each shortlisted site's frames in refs/<slug>/frames/, then tile them, one row per site:
bash bin/sheet.sh $J/refs/sheet.jpg 3 480 <three frames per site, in shortlist order>

# 3  Build: one builder per variant, in parallel. Each gets variants/<v>/PROMPT.md.
bin/candid-run --job $J --stage build --role builder --variant a \
  --cli codex --model gpt-6.3-astra --effort high --prompt variants/a/PROMPT.md --cwd variants/a

# 4  Judge: film (snapshots site/ per round) and check every variant, score it with every family that didn't build it, then sum up.
bin/judge.py film  $J 1
bin/judge.py score $J 1
bin/judge.py sum   $J 1
#    Fix: each builder gets its own judged fixes and failed gates. Then film, score and sum round 2.
bin/fix.py $J 1

# 5  Review: one page with every variant; open it, or publish it as a Conductor artifact.
bin/board.py $J $J/review          # each variant at its best round

# Cost: agent-hours, tokens, spend (should be 0) and notional API cost, from ledger.jsonl.
bin/cost.py $J
```

`candid-run` appends a line to `ledger.jsonl` for every agent run. Nothing here deploys, publishes or spends.
