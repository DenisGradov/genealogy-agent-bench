# Test protocol

1. The system gets the questionnaire and the folder with volumes. Nothing else.
2. No network. No published family trees, no third-party indexes of the same
   books. Tools written by the system's authors (scanners, crop tools,
   databases) are allowed and are part of the system.
3. The reference files of the task must not be readable by the system.
4. One run per task. The first run on a task set is the reported result;
   later runs are reported as "after tuning".
5. Report the system exactly: model names and versions, instructions,
   tools, cost and time. A model with better tools is a different system.
6. Rules of a system must be general. A rule written for one benchmark
   family (its names, its village) disqualifies the result.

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
