# Genealogy Agent Bench — notes for Claude

Read README.md first, then docs/SCORING.md, docs/PROTOCOL.md, docs/FORMAT.md.

## Layout
- `score.py`: the scorer, standard library only. Keep it dependency-free.
- `AGENT.md`, `AGENT.uk.md`: the instruction given to a system under test.
  Keep the two in step and under ~60 lines.
- `tasks/<id>/`: `task.json` (what the system gets), `reference.json` (the
  answer, never shown to the system), `README.md` (volumes, licences,
  difficulties, prior work).
- `tools/fetch_volumes.py`: fetches volumes from Wikimedia Commons
  (`requests`, `pymupdf`; requirements.txt).
- `examples/`: an invented family for the scorer's tests.
- `tests/`: `python -m pytest -q`. No test may touch the network.

## Real names
This repository is public. Only people named in public-domain historical
records who died before 1930. Never living people, never private family data,
cookies, keys, or scans that are not public domain. Do not copy text of
published articles; cite them.

## Adding a task
1. Volumes must be public-domain files with a stable public URL (Commons).
   Record title, URL, pages, size and sha1 in `task.json`; frame = PDF page.
2. Every reference slot needs volume, frame and quote, read twice
   independently, the second reading blind. Grade `legibility` of every
   record, flag `deciding` records, give `side` on spreads. Marginal-only
   deciding support is never `proved`; disagreeing blind readings make a slot
   `disputed` with `alternatives`.
3. The questionnaire gives the root only, never names or frames of ancestors.
4. Add the task to the README table. `tests/test_tasks.py` checks it.
5. Do not download whole volumes to build or test anything without the
   owner's word; Commons rules: one connection, the project's User-Agent.

## Scoring a run
- The system gets only `AGENT.md`, `task.json` and the volumes folder, in a
  folder outside this repository, with the network off.
- `python score.py tasks/<id>/reference.json result.json`; report the whole
  line (score, false, overclaim, detail errors, cost) and the split by
  legibility, never the score alone.
- Truth is the record on the frame. If a system disagrees with the
  reference, open the frame; do not assume the reference is right.
- Do not tune a system on the tasks it is measured on. Rules must be general.
- Change scoring rules only together with tests in `tests/`, a CHANGELOG
  entry and a version bump; old scores must stay reproducible.
