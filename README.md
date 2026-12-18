# Candid

A production studio run by agents and checked by people. Part of Manners by Terraform Works.

> **Status, 18 Dec 2026: early. Not ready for use outside Terraform Works.** The spec, the job-folder contract and the scripts from our first job are here. No licence has been chosen yet.

## What it does

You write a brief. Candid returns several original, judged variants of a landing page and a board to pick from. Then it delivers the pick as responsive code.

1. **References.** Candid films sites you admire. A model scores each one against the *feeling* you asked for, and the best few become the bar.
2. **Build.** Several builder agents, each from a different model family, make original variants in parallel. Each works in its own folder.
3. **Judge.** Each variant is filmed at fixed scroll points on desktop and phone. A model that did not build it scores it next to the references. The builder fixes what the judge found, and the loop repeats until the bar is met.
4. **Review.** One board shows every variant side by side. A person picks. Models filter; people decide taste.
5. **Deliver.** The pick passes speed, accessibility and layout checks, then you get a handoff.
6. **Learn.** Each job's lessons go into the skills, so the next job starts better.

The full design is in [SPEC.md](SPEC.md). The folder every job writes is in [docs/job-folder.md](docs/job-folder.md). The commands, stage by stage, are in [docs/running-a-job.md](docs/running-a-job.md).

## Rules for work made with Candid

- Delivered work is original. Fonts and assets are licensed, and every source is recorded.
- References are studied, never copied. A private study of a reference is never delivered or published.
- Nothing is deployed, published or paid for without the owner's explicit OK.

## What it needs

macOS or Linux, Google Chrome, ffmpeg, Node 20 or later, Python 3, and at least one agent CLI: [Codex](https://github.com/openai/codex), [Claude Code](https://docs.claude.com/en/docs/claude-code) or Antigravity.
