**English** | [Українська](README.uk.md)

# Genealogy Agent Bench

A benchmark for building family trees from scanned handwritten archive books.
Any system can take it: a model with tools, a pipeline, a person. It measures
how much of the provable tree is found and how much is invented.

Scorer 1.0.1, task set 1.0.1 ([CHANGELOG.md](CHANGELOG.md)).

## A task

Input: [AGENT.md](AGENT.md) (the instruction), `task.json` (one person: name,
birth year, village) and page images of public-domain volumes: 650 to 3200
frames per volume, the village is one of many. Output: `result.json`: each
ancestor by place in the pedigree (`F` father, `FM` father's mother, ...),
`proved` or `likely`, with volume, frame and quote.

31 tasks, 198 ancestors, 11 volumes from three places: [tasks/README.md](tasks/README.md).

## Score

| Per ancestor | Points |
|---|---|
| right person, right status | 1 |
| right person, `likely` where `proved` | 0.5 |
| right person, `proved` where only `likely` | 0 (overclaim) |
| wrong person, `proved` / `likely` | −2 / −0.5 |
| nothing | 0 |

Score = points / ancestors in the reference, in %. Slots where two readings of
the record disagree are `disputed`: either reading is accepted. Results are
split by legibility of the deciding record (`clear`, `hard`, `marginal`).
Rules: [docs/SCORING.md](docs/SCORING.md).

## Results

[PROFILE.md](PROFILE.md): five scores per system. **Whole** is the task above,
from scratch. **Find** (the right pages), **Read** (the handwriting), **Link**
(people across records) and **Honest** (no wrong or overclaimed ancestors) show
what a system is good for; cost per right ancestor shows its value.
Definitions: [docs/SCORING.md](docs/SCORING.md#skill-profile-10).
[LEADERBOARD.md](LEADERBOARD.md): the end-to-end table with spread over runs.

Two kinds of entrants: **Models** (the same simple agent,
`agents/simple_agent.py`, for every model) and **Systems** (any engine that
hands in `result.json`).

<!-- results:start -->

| Scorer | Task set | Tasks | Latest run | End-to-end runs | Reading frames | Linking runs |
|---|---|---|---|---|---|---|
| 1.0.1 | 1.0.1 | 31 | 2026-12-05 | 395 | 481 | 800 |

| System | Whole | Find | Read | Link | Honest | $ / right ancestor |
|---|---|---|---|---|---|---|
| gpt-6.2-sol | 68.4¹ | 78.3¹ | 80.6 | 87.9 | 89.7¹ | 0.12 |
| claude-opus-5-5 | 65.3 | 69.7 | 89.7 | 67.4 | 94.4 | 0.21 |
| claude-sonnet-5-5 | 43.7 | 60.6 | 83.0 | 58.6 | 89.7 | 0.15 |
| claude-haiku-5-5 | 5.6 | 17.3 | 50.2 | 40.7 | 76.8 | 0.21 |
| claude-fable-5-2 | – | – | 88.5 | 76.8 | – | – |
| gemini-4-carbon | – | – | 86.0 | 86.6 | – | – |
| gemini-3.8-flash | – | – | 76.5 | 60.1 | – | – |
| claude-opus-4-8 | – | – | 74.5 | 63.6 | – | – |
| gemini-3.1-pro-preview | – | – | 69.6 | 65.7 | – | – |
| qwen4-max | – | – | 60.7 | 71.0 | – | – |
| grok-4.7 | – | – | – | 84.1 | – | – |
| kimi-k3.1-pro | – | – | 42.5 | 78.0 | – | – |
| grok-4.3 | – | – | 40.5 | 33.1 | – | – |
| gpt-5.4 | – | – | 32.2 | 27.5 | – | – |
| mistral-large-4-0 | – | – | 32.0 | 66.7 | – | – |
| deepseek-flash | – | – | 29.8 | 80.1 | – | – |
| gpt-5 | – | – | 27.1 | 61.1 | – | – |
| gpt-6-luna | – | – | 20.2 | 47.7 | – | – |
| gpt-4o | – | – | 17.8 | 17.2 | – | – |
| glm-5.4 | – | – | 6.9 | 73.5 | – | – |
| claude-haiku-4-5 | – | – | 6.1 | 15.7 | – | – |
| hy4 | – | – | 5.7 | 8.6 | – | – |
| claude-opus-4-6 | – | – | – | 73.0 | – | – |
| claude-opus-5-5_effort-high | – | – | – | 72.5 | – | – |
| deepseek-v4-pro | – | – | – | 69.4 | – | – |

A dash: not measured or too few runs (fewer than 3 end-to-end runs, the 21 common frames, all 31 linking tasks). Every model ran at its API default effort (GPT-5.4 answers without reasoning at its default). Full table: [PROFILE.md](PROFILE.md). ¹ One run per task instead of three: the number moves by a few points between runs.

All runs here used instruction 1.0, which did not yet state that no ancestor is proved more firmly than the link below; the strongest systems lost 2 to 8 points to it ([CHANGELOG.md](CHANGELOG.md)).

Systems run on a few tasks only (engines, coding agents) are compared on exactly the same tasks:

**Six tasks of three places**
ternivka-1, ternivka-3, ternivka-18, pushkarna-1, pushkarna-5, cherep-5 (6 tasks).

| System | Score % | Wrong ancestors | Overclaims | $ / task | Min / task | Runs | Offline check |
|---|---|---|---|---|---|---|---|
| codex-cli_gpt-6.2-astra_i1.1 | 86.0 | 2.0 | 1.0 | 2.75 | 6.8 | 1 | log checked |
| codex-cli_gpt-6.2-astra | 84.0 | 0.0 | 4.0 | 3.04 | 8.1 | 1 | log checked |
| deephoard-core-0.5_opus-5.5 | 80.0 | 0.0 | 5.0 | 12.81 | 24.8 | 1 | log checked |
| deephoard-core-0.4dev_opus-5.5 | 77.0 | 0.0 | 4.0 | 11.10 | 21.0 | 1 | log checked |
| simple-agent_gpt-6.2-sol | 71.0 | 1.0 | 2.0 | 0.71 | 3.5 | 1 |  |
| deephoard-core-0.5_gpt-6.2-astra | 65.0 | 4.0 | 3.0 | 15.18 | 43.9 | 1 | log checked |
| simple-agent_claude-opus-5-5 | 57.7 | 0.0 | 0.3 | 0.90 | 2.2 | 3 |  |
| simple-agent_claude-sonnet-5-5 | 40.0 | 0.3 | 0.3 | 0.51 | 2.5 | 3 |  |
| simple-agent_claude-haiku-5-5 | 10.3 | 0.7 | 0.0 | 0.13 | 1.7 | 3 |  |

More such tables: [COMPARE.md](COMPARE.md).

![End-to-end score per system](charts/whole.png)

![Skill profile](charts/profile.png)

![Score against cost](charts/cost.png)

![Reading and linking by model generation](charts/generations.png)

<!-- results:end -->

Floors: an empty answer scores 0 %; the father's name taken from the
patronymic without opening a book scores 8.3 %.

## Run in five minutes

```
pip install -r requirements.txt anthropic        # or openai
python tools/fetch_volumes.py tasks/ternivka-1/task.json --out work/volumes   # 4.1 GB, polite
python agents/simple_agent.py tasks/ternivka-1/task.json --volumes work/volumes \
    --out work/result.json --provider anthropic --model claude-opus-5-5 --max-usd 6
python score.py tasks/ternivka-1/reference.json work/result.json
```
The download takes longer than five minutes; the run itself takes two.
The agent refuses to run without `--max-usd` and without a price for the model.
All models: `tools/run_all.py models.json --volumes DIR --max-total-usd N`.

Your own system: give it `AGENT.md`, `task.json` and the volumes folder,
nothing else, network off, and score its `result.json`
([docs/PROTOCOL.md](docs/PROTOCOL.md)). Report the whole score line with the
scorer and task set versions.

## Limitations

- **Finding the sources is not measured.** Every task hands the system the
  volumes that hold the family. Which books exist for a village, where they
  are kept and where a family moved from is a large part of real research,
  and the scores in the table do not cover it: they say how well a system
  works once the right books are on the table. A first, experimental measure
  of that step is the source track (`tools/source.py`, docs/SCORING.md): a
  frozen catalogue of 2837 archive files and 44 questions. Where the
  question names the district the track is too easy (the cheapest model
  scores 95 %); where the district is withheld the models spread from 25 %
  to 96 %. One guberniya so far, not in the table.
- Three villages, eleven volumes, revision and confession lists only. No
  parish registers yet. Tasks of one village share volumes.
- The references were read by models: twice blind, the lead looked at the
  deciding frames, 54 frames were read a third time. No reference was checked
  by a professional genealogist. Where readings differ the slot is `disputed`.
- A person is matched by first name within a pedigree slot; a namesake in the
  right slot counts as right. Patronymic and surname errors are counted
  separately as detail errors.
- The answers are public, and for Ternivka a published article exists. Runs
  must be offline. A private set of four families is kept to check that public
  scores are not the result of fitting.
- No human baseline yet.

## Add a task

Public-domain scans, people dead before 1930, two blind readings, legibility
graded, deciding records flagged: [docs/PROTOCOL.md](docs/PROTOCOL.md#building-a-reference),
[docs/FORMAT.md](docs/FORMAT.md).

## Related

[DeepHoard](https://github.com/DenisGradov/DeepHoard): open indexer that finds
surnames in handwritten parish registers.

## License

MIT for code. Scans stay on Wikimedia Commons under their own tags (each task's README).
