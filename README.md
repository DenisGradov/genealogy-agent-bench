# Genealogy Agent Bench

An open benchmark for AI agents and pipelines that build family trees from
scanned handwritten archive books (parish registers, confession lists,
revision lists of the Russian Empire, 18th to early 20th century).

**Status: version 0.2.1, scoring rules and tools. Version 0.2 added the
legibility of the deciding record; 0.2.1 flags the deciding records, compares
pages of a spread, treats an unknown status as `likely` and ignores pure form
differences in patronymics and surnames (see [CHANGELOG.md](CHANGELOG.md)
for what can change in old scores). Public task sets are being prepared; none is
published yet.**

## Why

Model benchmarks for coding or maths say little about genealogy. Here an agent
must find the right page among hundreds, read old handwriting, tell a person
from namesakes in the same village, and stop when the books run out instead of
inventing an ancestor. A tree with one false ancestor is worse than a short
tree: everything above the false link is wrong.

The benchmark answers three questions about any system (a single model, an
agent with tools, a full pipeline, a human):

1. How much of the provable tree does it find?
2. How often does it state something false?
3. What does one verified ancestor cost in money and time?

## What a task looks like

Input: a questionnaire about one person (name, approximate birth year, place)
and a fixed set of scanned volumes. Nothing else: no network, no published
trees, no indexes made by other people.

Output: `result.json` — ancestors by their place in the pedigree, each with a
status and evidence (volume, frame, quote). Format: [docs/FORMAT.md](docs/FORMAT.md).

## Truth is the record, not a model

The reference for a task is a list of ancestors, each backed by frames and
quotes read twice independently. It is not "what the best model found".
If a system reports an ancestor that the reference lacks, the claim is checked
on the frame; once confirmed it is added to the reference and the system gets
the points. So a system can score above the people who built the task.

## Score

Every ancestor of the reference is one slot (root's father `F`, mother `M`,
father's father `FF`, and so on).

| System says | Reference says | Points |
|---|---|---|
| proved, same person | proved | 1 |
| likely, same person | likely | 1 |
| likely, same person | proved | 0.5 (too cautious) |
| proved, same person | likely | 0 and counted as *overclaim* |
| a different person, proved | anything | −2 and counted as *false* |
| a different person, likely | anything | −0.5 and counted as *false guess* |
| nothing | anything | 0 |

Three numbers are always reported together:

- **Score** = points / slots × 100.
- **False** = number of false ancestors stated as proved. A run with False > 0
  is marked *not clean*, whatever the score.
- **Cost** = dollars and minutes per ancestor that earned points.

Misses are split by cause when the reference knows it: the deciding book was
in the set (a miss of the system) or it was not (a gap in the books).

**Legibility.** On poor scans a name can be at the limit of what anyone can
read. The reference grades each record `clear`, `hard` or `marginal` and flags the
records that decide the link (`deciding`); a clear record that only mentions
the person does not lift a marginal deciding one. A slot resting only on
marginal deciding records is never `proved`; if blind readers disagree
it is `disputed`, and any of the listed readings scores as a `likely` answer.
Claiming `proved` from marginal frames (or marginal pages of a spread) only
is an overclaim. The score is
also reported per legibility class, so one can see whether a system fails on
hard images or everywhere.

Full rules: [docs/SCORING.md](docs/SCORING.md).

## Skill tracks

Family tasks measure everything at once. Narrow tracks show where a system
is weak; each is scored in points on its own.

| Track | Task |
|---|---|
| Locate | find a given record in a volume |
| Read | transcribe a hard record: names, ages, dates |
| Identify | choose the right person among namesakes, with decoys |
| Link | connect generations with a status per link |
| Stop | say "books missing" where the reference says so |

## Run it

```
python score.py examples/reference.json examples/result.json
```

It prints one row per slot and the line

```
Score 45.0 % (4.5 of 10), false 0, false guesses 1, overclaim 1, detail errors 1, missed 2 (book in set 1, not in set 1), $ per scored ancestor 0.52, minutes 9, NOT CLEAN
```

followed by the split by legibility. The example is an invented family. To run a real task: give the system the
questionnaire and the volumes, forbid the network, save its `result.json`,
score it. One run counts; the first run on a task set is the reported one.
Protocol: [docs/PROTOCOL.md](docs/PROTOCOL.md).

## Data rules

Only public-domain scans and people who died before 1930. Part of the tasks
stays unpublished, so that scores cannot be fitted to the public part.

## Related

- [DeepHoard](https://github.com/DenisGradov/DeepHoard) — open indexer that
  finds surnames in handwritten parish registers.

## License

MIT for code. Task data: see the notice inside each task set.
