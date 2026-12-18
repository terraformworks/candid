# Candid: spec

Draft v0, 18 Dec 2026. Written by Claude Opus 5.5, Candid's lead builder, from Arnav's brief of 18 Dec 2026. Lines marked *proposal* are mine and not yet approved by Arnav. Open questions are `Needs Arnav` issues in Linear (Production Studio project, TER-364 to TER-369).

## What Candid is

Candid is a production studio run by agents and checked by people. A client brief goes in. Several original variants come out. Each is judged against award-level references by a model that did not build it, and a person picks one. Websites come first: landing pages, then marketing sites. Brand kits, launch films and motion assets follow later.

What sets it apart from an agency is the loop. Arnav proved it by hand on 18 Dec 2026 with calibration clones and a vibe board of 233 sites.

## The job lifecycle

A job is one folder: `$CANDID_HOME/jobs/<job-id>/` (default `~/.candid`). Jobs never enter this repository, because the repository is public and a job holds client words, third-party frames and private clones (*proposal*, TER-369). The full contract is in [docs/job-folder.md](docs/job-folder.md).

| # | Stage | Who | Writes |
|---|---|---|---|
| 0 | Intake | Client, director | `job.json`, `brief.md`, `copy.md` |
| 1 | References | Film script, a judge model | `refs/<slug>/` (video, frames, `score.json`), `refs/shortlist.json` |
| 2 | Calibration | A builder, a judge | `calibration/<slug>/REPORT.md` with LIKENESS 0–10. Private, never delivered |
| 3 | Build | Builders, in parallel | `variants/<v>/site/`, `BUILD.md`, `ASSETS.md` |
| 4 | Judge | Film script, judges, then the builder | `judge/r<n>/<v>/` (frames, `scores/<judge>.json`), `variants/<v>/FIXES.md` |
| 5 | Review | Client, Arnav | `review/board.html`, `review/comments.jsonl`, `review/pick.json` |
| 6 | Deliver | Director, checker | `delivery/site/`, `delivery/checklist.json`, `delivery/HANDOFF.md` |
| 7 | Learn | Director | `LESSONS.md`, then a PR into `skills/` |

Every agent run adds one line to `ledger.jsonl`: stage, role, model, CLI, start, end, and tokens when the CLI reports them. That line is the job's cost record.

**References.** The script films each candidate site as a scroll video plus frames. A judge model watches or reads them and scores each one against the *feeling* in the brief, not its look. The top three to five become the shortlist.

**Calibration** is optional for each job. It is a private clone of one to three references. It teaches builders a reference's craft and gives judges a measured scale. Clones from earlier jobs are reused. A clone is never delivered, sold, published or committed.

**Build.** Each builder gets the same brief and its own folder, with a different direction where the brief allows one. A builder may read the references' frames and the clone notes. It may not copy their words, code or assets.

**Judge.** The script films every variant at fixed scroll points on desktop (1440×900) and phone (390×844). Judges get these frames with reference sheets and score the rubric below. The builder fixes the top differences it can confirm in the frames. Then the variant is filmed and judged again.

**Review.** One board shows every variant side by side, with frames, scores and a live link. The client and Arnav comment and pick. Comments become fixes for the picked variant.

**Deliver.** The picked variant becomes production code, responsive on desktop and phone. It passes the checker's gates and gets a handoff note. A deploy preview is made only after Arnav's OK, because hosting is spend and a preview is publishing.

**Learn.** The director writes what worked and what failed. Lessons go into the skill family by PR, so the next job starts better.

## Roles

| Role | Does | Model (*proposal*, TER-366) |
|---|---|---|
| Director | Writes the job brief, shortlists references, assigns variants, runs the loop, keeps the ledger. Never builds or judges. | Claude Opus 5.5 or Fable 5.2 |
| Builder | One per variant, in its own folder. Fixes its own variant after each round. | One family per variant: GPT-6.3 Astra, Claude, Gemini 4 Neon |
| Judge | Scores variants from frames against references. Sees neutral labels (V1, V2…), never builder names. | Only families that did not build the variant |
| Checker | Pass-or-fail scripts: overflow, speed, contrast, reduced motion, asset sources | None |
| Reviewer | Picks the winner | Client and Arnav |

**People pick, models filter.** Our internal research of 16 Dec 2026 found published results where model judges agree with human experts about 60% of the time, and about 90% only when the gap is large. Model scores decide what to fix and what is fit to show. A person decides what wins.

**How agents run.** Builders and judges are CLI agents by default (`codex exec`, `claude -p`, `agy -p`), with a fixed prompt and folder. A builder runs as a Conductor session only when someone wants to watch it or talk to it (*proposal*). Each model family has its own quota, so families run in parallel without starving each other. On 18 Dec 2026 Gemini's weekly quota was at 0%, so job 1 runs on Astra and Claude only.

## Quality bar and rubric

**Gates.** The checker runs these, and all must pass before review:
- No horizontal overflow at 320, 390, 768, 1280 and 1440 px wide.
- At least 50 fps at fixed scroll points on desktop, or 25 fps for WebGL under software rendering.
- Body text meets WCAG AA contrast. Motion stops under `prefers-reduced-motion`.
- First load under 3 MB, not counting fonts and video.
- Every asset and font is listed in `ASSETS.md` with its source and licence. Nothing is copied from a reference.

**Scores.** Judges score 0–10 from the filmed frames and the reference sheets:

| Score | Question |
|---|---|
| Fit | Does it give the feeling the brief asks for (not the references' look)? |
| Craft | Type, spacing, rhythm, motion and detail, next to the references in the same call |
| Originality | Would a visitor think of a reference, or of a generic AI page? The brief lists banned defaults |
| Clarity | Does the first screen say what this is? Is there one clear next action? |
| Mobile | Is the phone version designed, or just shrunk? |

In the same call, the judge also scores Craft for each shortlisted reference. The bar is relative to that: a variant passes when every judge gives Fit 8 or more, Craft within 1 point of the references' median, and nothing below 7 (*proposal*). The 18 Dec clone runs moved ±0.3 between identical runs, so treat half-points as noise.

**Rounds.** Each judge returns its top five fixes. Stop when the bar is met or after three rounds. Keep the best round, not the last.

## Business model

This repository is public, so prices and margins are not written here until TER-364 and TER-365 are answered.

**Packages** (*proposal*, TER-365):
1. **Landing page.** Three judged original variants of one responsive page, a review board, and the pick delivered as code, within a day.
2. **Marketing site.** The landing page, plus up to five more pages in the picked direction.
3. **Launch kit**, later. Brand kit, launch film and motion assets. Needs spend approval for generation credits.

**Cost of a job** = agent-hours + model spend + people's minutes, all read from `ledger.jsonl`. We have not measured a job yet; job 1 does. My estimate before job 1 (inferred, not measured): 6 to 10 agent-hours over 3 to 4 hours of wall-clock time, no spend beyond our current plans, and 30 to 60 minutes of a person's time for the brief and the pick.

## Rules

- **Clones stay private.** Never deliver, sell, publish or commit a clone, or the words and assets copied into it.
- **Client work is original.** Use licensed fonts and assets, and record every asset's source.
- **No spending or publishing without Arnav's explicit OK.** That covers deploys, domains, credits beyond our plans (Higgsfield, hosting, paid APIs), and anything published under the studio's name.
- **Git.** No secrets. Run gitleaks before every push. Use feature branches and PRs, and never rewrite `main`.

## Open questions (Linear, `Needs Arnav`)

| Issue | Question |
|---|---|
| TER-364 | Is Candid the open tool, the paid studio, or both? |
| TER-365 | Who are the first clients, and what are the packages and prices? |
| TER-366 | Which models may play each role, and what is the monthly spend cap? |
| TER-367 | Where does review happen: Conductor artifacts, a web app, or both? |
| TER-368 | What may the studio publish under its own name? |
| TER-369 | The repo is public: what goes in it, which licence, and where do job records live? |

## Status

18 Dec 2026. Job 1 (our own company site) ran end to end. Three builders from two model families (Astra, Opus, Fable) made three original variants, and each was judged by the other family over up to three rounds. Every variant passes every gate. One met the bar. The review board is waiting for a pick. The job used 3.3 agent-hours, $0 of real spend, and $15 at notional API prices for the runs that report a price. The scripts in `bin/` now chain the stages (`new`, `build`, `loop`, `deliver`); see [docs/running-a-job.md](docs/running-a-job.md). `loop.py` and `build.py` chain steps that were each run by hand on job 1; they have not yet run a whole job themselves. The intake form, hosted review room and brand or film work come next.
