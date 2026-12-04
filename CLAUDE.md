# Genealogy Agent Bench — notes for Claude

Read README.md first, then docs/SCORING.md and docs/PROTOCOL.md.

- This repository is public. Never add real names of living people, private
  family data, cookies, keys, or scans that are not public domain.
- Truth is the record on the frame. A reference entry is valid only with
  volume, frame and quote, read twice independently. If a system disagrees
  with the reference, open the frame; do not assume the reference is right.
- When you run a system on a task: forbid the network and the reference
  files, save `result.json` in the format of docs/FORMAT.md, score it with
  `python score.py reference.json result.json`, report the whole line
  (score, false, overclaim, detail errors, cost), never the score alone.
- Grade the legibility of every reference record (`clear`, `hard`,
  `marginal`; docs/PROTOCOL.md), flag the records that decide the link
  (`deciding: true`) and give `side` on two-page frames. Marginal-only
  deciding support is never `proved`;
  disagreeing blind readings make a slot `disputed` with `alternatives`.
  Report the split by legibility with the score line.
- Do not tune a system on the tasks it is measured on. Rules must be general.
- Change scoring rules only together with tests in `tests/` and a note in
  the README status line; old scores must stay reproducible.
