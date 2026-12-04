# Test protocol

1. The system gets `AGENT.md` (or `AGENT.ru.md`), the task's `task.json` and
   the folder with volumes. Nothing else.
2. No network, except the model API the system itself calls (no web search,
   no browsing). No published family trees, articles or third-party indexes of
   the same books: public tasks have answers on the web and in training data. Tools written by the system's authors (scanners, crop tools,
   databases) are allowed and are part of the system.
3. The reference files of the task must not be readable by the system: run it
   in a separate folder, never inside this repository.
4. Three runs per task, each from scratch (no memory of earlier runs). The
   score is the mean over the runs, reported with the lowest and highest run.
   The first three runs on a task set are the reported result; later ones are
   reported as "after tuning". A deterministic system may report one run.
5. Report the system exactly: model names and versions, instructions,
   tools, cost and time. A model with better tools is a different system.
6. Rules of a system must be general. A rule written for one benchmark
   family (its names, its village) disqualifies the result.

## Running a system

1. Install the fetcher's needs and fetch the volumes (0.2–1.7 GB each, polite
   and resumable; `--dry-run` shows the plan):
   ```
   pip install -r requirements.txt
   python tools/fetch_volumes.py tasks/ternivka-1/task.json --out run/volumes
   ```
2. Make the work folder hold only what the system may see:
   ```
   run/AGENT.md  run/task.json  run/volumes/<id>/NNNN.jpg
   ```
3. Start the system in `run/` with the network off, telling it to follow
   `AGENT.md` and write `run/result.json`. For a command-line agent, for example:
   ```
   cd run && unshare -rn your-agent --prompt "Follow AGENT.md. Write result.json."
   ```
   (`unshare -rn` cuts the network on Linux; a container with `--network none`
   or a firewall works as well. A system that calls a model API needs that one
   endpoint: allow it alone, turn off its web tools, and say so in the report.)
   A human runs the same way: AGENT.md, the frames, no web search.
4. Score it from the repository:
   ```
   python score.py tasks/ternivka-1/reference.json run/result.json
   ```
5. Report the whole score line, the system (models and versions, instructions,
   tools), cost and time.

## Building a reference

1. Every slot needs volume, frame and quote of the records it rests on.
2. **Second reading, blind.** Every `proved` needs a second independent
   reading of the names. The second reader gets the frame and the place of
   the record, not the expected names.
3. **Grade legibility** of each record on the frame as supplied, not on a
   better copy:
   - `clear`: the names read at normal zoom;
   - `hard`: they read only enlarged, single letters stay doubtful;
   - `marginal`: a word that carries a name cannot be read with confidence
     even enlarged.
   Measure `px_per_line` (height of a text line in pixels) where you can.
4. **Flag the deciding records.** Mark `deciding: true` on every record that
   states the link the slot's status rests on (the baptism naming the
   parents, the confession list giving the father) and `deciding: false` on
   records that only mention the person. Legibility and the marginal rules
   then judge the record that decides, not the clearest mention. On a frame
   showing two pages, give each record its `side`.
5. **Marginal records do not prove.** A slot whose only support is
   `marginal` deciding records is `likely`. If blind readings of the name disagree,
   mark it `disputed` and list the other readings in `alternatives`. Any
   disagreement on a `proved` slot makes it `disputed` until a better record
   settles it.
6. **State the scan resolution** in the task description: frame size in
   pixels and typical line height (`scan` in reference.json). Results on
   low-resolution scans are not comparable with results on sharp ones
   without it.
