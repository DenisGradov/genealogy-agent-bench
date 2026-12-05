# Changelog

## Codex CLI with instruction 1.1 (2026-12-05)

`results/codex-cli_gpt-6.2-astra_i1.1`: 23 of the 31 tasks, one run each
(the subscription's usage limit stopped the rest): 81.2 %. COMPARE.md has the
table on these 23 tasks; the other systems there ran instruction 1.0.

## 1.0.1 (2026-12-05)

- Task set: pushkarna-5, slot MFM accepts the reading «Евгения Сидорова» of
  1782 next to «Ксения Фомина» of 1795 (the first name on the page is
  unclear; both readers gave it for the same line).
- Scorer: a surname written as two readings through a slash («A/B») matches
  if either reading does. Only the count of surname errors can change.
- All stored results are rescored; the tables are rebuilt.

## Source track, experimental (2026-12-05)

`tools/source.py`, `tracks/source/`: which files of an archive catalogue to
open for a person, without the network. The catalogue is frozen: titles of
2837 files of three archive inventories as published on Wikimedia Commons.
44 questions. 20 name the place and the uezd (three families of the task
set, 17 villages): saturated, the cheapest model scores 94.9 %. 24 withhold
the uezd and hide the village's own files (`tracks/source/uezd_questions.json`,
`--withheld`): models spread from 25 % to 96 %. Not part of the profile
table. Rules and results in docs/SCORING.md, «Source track».

## Instruction 1.1 (2026-12-05)

`AGENT.md` now states a rule the references always applied: no ancestor is
proved more firmly than the link below (a mother named outright as the
mother of a woman who is herself only the father's wife is `likely`). 36 of
the 198 reference ancestors are `likely` for this reason alone. Scorer and
task set are unchanged (1.0).

Every result published so far was run with instruction 1.0, which did not
state the rule, so such `proved` answers were scored as overclaims (0 instead
of 1). Share of the lost points that comes from this: Opus 5.5 10 of 11
overclaims in 93 runs (about 1.7 points of the score), GPT-6.2 Sol 6 of 9 in
31 runs (about 3 points), Codex CLI 4 of 4 on six tasks (8 points), DeepHoard
Core 0.5 2 of 5 on six tasks (4 points), Sonnet 5.5 0 of 3. Old runs are not
rescored: the systems did not see the rule. New runs use instruction 1.1 and
are reported as such.

## 1.0 (2026-12-04)

One scoring change since 0.2.1: forms of one first name are one name
(docs/SCORING.md, «First names»). Found by the first real runs: a right person
written «Евдотья» for «Авдотья» was scored as a wrong one. Old scores can
only go up.

- Task set 1.0: 31 tasks (`tasks/README.md`, `tasks/TASKSET.json`) from three
  places: Ternivka (Kiev guberniya, revision lists 1795–1834), Pushkarna
  (Sloboda Ukraine, revision lists 1782–1816), Cherepashyntsi (Podolia,
  confession lists 1802–1855). Every reference was read twice blind; 54
  deciding frames were read a third time blind at acceptance.
- `agents/simple_agent.py`: one loop and four tools for every model
  (Anthropic, OpenAI, Google, any OpenAI-compatible server), hard step and
  money limits.
- `tools/run_all.py`, `tools/leaderboard.py`, `tools/baselines.py`; results
  in `results/<system>/<task>/runN.json`; `LEADERBOARD.md`.
- Skill profile: Whole, Find, Read, Link, Honest, with cost per right
  ancestor (docs/SCORING.md, «Skill profile»); reading track on 85 frames,
  linking track on transcriptions; `tools/tracks.py`, `tools/profile.py`.
- Documentation in English and Ukrainian (`README.uk.md`, `AGENT.uk.md`).
- Protocol: three runs per task, mean and spread; a score is always given
  with the task set version and the scorer version.

## 0.3 (2026-12-04)

A runnable benchmark. Scoring is unchanged: every 0.2.1 score stays the same.

- First public task `tasks/ternivka-1`: four revision lists 1795–1834 on
  Wikimedia Commons, 6 slots (3 clear, 3 hard).
- `AGENT.md`: the instruction handed to the system under test.
- `tools/fetch_volumes.py`: polite, resumable download from Commons with
  size and sha1 checks; renders pages to `volumes/<id>/NNNN.jpg`.
- docs/PROTOCOL.md: how to run a system; the model API a system calls is the
  only network allowed. docs/FORMAT.md: `task.json`; informational `born`
  and `note`.
- README rewritten as the front door; skill tracks moved to docs/SCORING.md.
- Tests: task references score 100 % against themselves; their volumes and
  frames exist in `task.json`; fetcher parsing, resume and retry logic.

## 0.2.1 (2026-12-04)

Fixes found by scoring real (private) data.

- Status: an answer whose status is missing or neither `proved` nor
  `likely` is scored as `likely` (before: 0 and an overclaim when the person
  matched) with a result warning listing the slots (`result_warnings` in the
  JSON output).
- Details: patronymics and surnames are compared by form. Forms of one
  patronymic (Семенов / Семенович / Семеновна / Семенова дочь) and the male
  and female forms of one surname (Иванов / Иванова, Писарец / Писарцова)
  are equal under a conservative stem rule (docs/SCORING.md, rule 2); a
  mother's married surname (her husband's in the reference) is not an
  error; new optional `patronymic_variants` and `surname_variants`. An empty
  field on either side is not compared, as before.
- Spreads: optional `side` on evidence items; the unreadable-record rule
  compares (volume, frame, side) when both items give a side, else frames.
- Deciding records: optional `deciding` on reference evidence items; when a
  slot flags any, only those count for its legibility and the marginal
  rules. The example reference flags them and adds a clear non-deciding
  mention to FFF; its score and split are unchanged.
- What can change in old scores: docs/SCORING.md, «What can change between
  0.2 and 0.2.1».

## 0.2 (2026-12-04)

- Legibility of the deciding record. Reference evidence items may carry
  `legibility` (`clear`, `hard`, `marginal`), `px_per_line` and `readings`;
  slots may be `disputed` with `alternatives`. Optional `scan` block with
  frame size and line height.
- Scoring: a disputed slot accepts the reference person or any alternative
  and is scored as `likely`; a reference `proved` resting only on marginal
  records is scored as `likely` with a warning; `proved` citing only marginal
  frames is an overclaim; results are split by legibility class.
- Results may report `legibility`, `uncertain` and `alternatives`; counted in
  the report, no points.
- Names: Greek `θ`, fita `ѳ` and barred `ө` normalise to `ф`.
- Protocol: blind second reading for every `proved`, how to grade
  legibility, scan resolution in the task description.
- References without the new fields score exactly as in 0.1.

## 0.1

- Scoring rules, scorer, protocol, invented example.
