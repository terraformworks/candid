# The job folder contract

18 Dec 2026, Claude Opus 5.5 (*proposal*). Every script and agent reads and writes only these paths, so any stage can be rerun, and any model can play any role.

```
$CANDID_HOME/jobs/<job-id>/          default CANDID_HOME=~/.candid
  job.json                           intake, see schema/job.schema.json
  brief.md                           the client's words, unedited
  copy.md                            the words that go on the page, if the client has them
  ledger.jsonl                       one line per agent run (see below)
  refs/
    shortlist.json                   [{slug, url, fit, why}] best first
    <slug>/video.webm                steady scroll, desktop
    <slug>/frames/NNN-<y>.jpg        one frame per step
    <slug>/score.json                {fit 0-10, why}
    sheet.jpg                        the shortlist's frames tiled, for judges
  calibration/<slug>/                private clone study: REPORT.md (LIKENESS), NOTES.md. Never delivered
  variants/<v>/                      v = a, b, c …
    PROMPT.md                        exactly what the builder was told
    site/index.html                  the variant; everything it needs sits under site/
    BUILD.md                         the idea in one paragraph, sections, techniques, what is unfinished
    ASSETS.md                        every font, image, sound and library: source, licence
    FIXES.md                         per round: each judge fix, done or refused, and why
    log/                             raw CLI output
  judge/r<n>/<v>/
    desktop/NNN-<y>.jpg              1440×900 frames at fixed points
    phone/NNN-<y>.jpg                390×844 frames at fixed points
    sheet-desktop.jpg, sheet-phone.jpg
    checks.json                      checker gates, pass or fail with numbers
    scores/<judge>.json              see "Judge output"
  review/
    board.html                       every variant side by side, for the client and Arnav
    comments.jsonl                   {at, who, variant, where, text}
    pick.json                        {at, who, variant, why}
  delivery/
    site/                            the production export
    checklist.json                   gates rerun on the export, plus the handoff items
    HANDOFF.md                       what it is, how to run it, what is not done
  LESSONS.md                         what this job taught, for the skill family
```

## Builder contract

A builder works only inside `variants/<v>/`. It may read `brief.md`, `copy.md`, `refs/` and `calibration/*/NOTES.md`.

It must leave:
- `site/index.html`, which opens from disk or from a static server with no build step. It is responsive from 320 px to 1440 px and wider.
- `BUILD.md` and `ASSETS.md` as above.

It must not:
- copy words, code, images or fonts from a reference or a clone
- fetch anything at runtime except fonts and libraries from a named CDN, listed in `ASSETS.md`
- spend money, deploy, publish, or run git writes.

## Judge output

```json
{
  "judge": "gpt-6.3-astra", "round": 1, "variant": "V2",
  "scores": { "fit": 0, "craft": 0, "originality": 0, "clarity": 0, "mobile": 0 },
  "reference_craft": { "<slug>": 0 },
  "fixes": [ { "where": "desktop 1800px", "what": "…", "fix": "…" } ],
  "verdict": "one sentence"
}
```

A judge never scores a variant built by its own model family. Variants are shown as V1, V2… in a shuffled order. `job.json` holds the mapping.

## Ledger line

```json
{ "at": "2026-12-18T04:30:00+05:30", "stage": "build", "role": "builder", "variant": "a",
  "cli": "codex", "model": "gpt-6.3-astra", "effort": "high",
  "start": "…", "end": "…", "exit": 0, "tokens": 123456, "usd": 0 }
```

`usd` is 0 when the run is inside a subscription plan. It is only non-zero for paid API calls, which need Arnav's OK.
