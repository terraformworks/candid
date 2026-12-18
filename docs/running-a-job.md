# Running a job

18 Dec 2026, Claude Opus 5.5. Job 1 ran these steps by hand. The scripts below now chain them. Install once with `npm install` in this repo. You need Chrome, ffmpeg, Python 3 and the agent CLIs named in `job.json`. Jobs live in `$CANDID_HOME/jobs/` (default `~/.candid`), never in this repo.

```sh
# 0  Intake: a job folder, job.json and one builder prompt per variant (cli:model:direction).
#    Judges default to Astra (codex) and Opus (claude); every variant needs a judge from another family.
J=$(bin/new.py --client "Acme" --brief brief.md --copy copy.md --refs-from <refs folder> \
      --variant "codex:gpt-6.3-astra:LIGHT. Optics as the material ..." \
      --variant "claude:claude-opus-5-5:SIGNAL. An instrument ..." \
      --variant "claude:claude-fable-5-2:MECHANISM. A precise machine ...")

# 1  References: put each shortlisted site's frames in refs/<slug>/frames/ and score.json, then tile them,
#    one row per site (or pass --refs-from to reuse an earlier job's refs/):
bash bin/sheet.sh $J/refs/sheet.jpg 3 480 <three frames per site, in shortlist order>

# 3  Build: every builder in parallel. Refuses agy builders whose quota is at 0%.
bin/build.py $J

# 4  Judge and fix until each variant meets the bar or hits the round limit, then the board and the cost.
bin/loop.py $J
#    The same, one step at a time:
#    bin/judge.py film|score|sum $J <round> [--only a,b]   film (snapshots site/), check, score, sum
#    bin/fix.py $J <round> [--only a] [--note "..."]       each builder fixes its own judged variant

# 5  Review: review/index.html shows every variant at its best round. To show it in Conductor, and each
#    variant live:
bin/board.py $J $J/review
bin/inline.py $J/judge/r<n>/<v>/site/index.html <workspace>/.context/artifacts/<name>/index.html --artifact
#    Record the pick: review/pick.json = {"variant": "c", "round": 2, "who": "...", "at": "...", "why": "..."}

# 6  Deliver: export the pick, rerun the checks, write checklist.json and HANDOFF.md. Deploys nothing.
bin/deliver.py $J

# Cost: agent-hours, tokens, real spend (should be 0) and notional API price, from ledger.jsonl.
bin/cost.py $J
```

`candid-run` writes a start line and an end line to `ledger.jsonl` for every agent run. Nothing here deploys, publishes or spends.
