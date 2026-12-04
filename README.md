# Genealogy Agent Bench

A benchmark for building family trees from scanned handwritten archive books.
Any system can take it: a pipeline, an agent with a prompt, a person.
It measures how much of the provable tree is found and how much is invented.

Version 0.3 ([CHANGELOG.md](CHANGELOG.md)).

## A task

Input: [AGENT.md](AGENT.md) (the instruction), `task.json` (one person: name,
birth year, village) and a folder of page images from public-domain volumes.
Output: `result.json`: each ancestor by place in the pedigree (`F` father,
`FM` father's mother, ...), `proved` or `likely`, with evidence: volume,
frame, quote. The reference was read from the frames twice, the second time
blind; it is the record, not a model's answer.

## Score

| Per ancestor | Points |
|---|---|
| right person, right status | 1 |
| right person, `likely` where `proved` | 0.5 |
| right person, `proved` where only `likely` | 0 (overclaim) |
| wrong person, `proved` / `likely` | −2 / −0.5 |

Score = points / ancestors in the reference. A false `proved` or an overclaim
makes the run *not clean*. Scores are split by legibility (`clear`, `hard`,
`marginal`). Rules: [docs/SCORING.md](docs/SCORING.md).

## Tasks

| Task | Region, period | Volumes | Slots | Legibility |
|---|---|---|---|---|
| [ternivka-1](tasks/ternivka-1/) | Kiev guberniya, revision lists 1795–1834 | 4 (4577 pages, 4.1 GB) | 6 | 3 clear, 3 hard |

## Run

1. `pip install -r requirements.txt`
2. `python tools/fetch_volumes.py tasks/ternivka-1/task.json --out run/volumes`
3. Copy `AGENT.md` and `tasks/ternivka-1/task.json` into `run/`. Nothing else, never the reference.
4. Run the system in `run/` with the network off; it writes `run/result.json`.
5. `python score.py tasks/ternivka-1/reference.json run/result.json`

Details and an example command: [docs/PROTOCOL.md](docs/PROTOCOL.md#running-a-system).

## Report a result

The whole score line, never the score alone, for example:
```
Score 83.3 % (5.0 of 6), false 0, false guesses 0, overclaim 0, detail errors 1, missed 1 (book in set 1, not in set 0), $ per scored ancestor 0.4, minutes 25, clean
```
plus the system (models and versions, instructions, tools), cost and time.
One run per task; the first run counts.

## Add a task

Public-domain scans, people dead before 1930. Every ancestor needs volume,
frame and quote, read twice (the second reading blind), with legibility graded
and the deciding records flagged: [docs/PROTOCOL.md](docs/PROTOCOL.md#building-a-reference).
Formats: [docs/FORMAT.md](docs/FORMAT.md).

## Limitations

- One public task so far. A score on one task is an anecdote.
- Public references can be memorised by models or found on the web (ternivka-1
  is in a published article). Runs must be offline; a private holdout set is
  kept to check that public scores hold.

## Related

[DeepHoard](https://github.com/DenisGradov/DeepHoard): open indexer that finds
surnames in handwritten parish registers.

## License

MIT for code. Scans stay on Wikimedia Commons under their own tags (see each task's README).
