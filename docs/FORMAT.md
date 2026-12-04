# File formats

## Slots
An ancestor is addressed by the path from the root: `F` father, `M` mother,
`FM` father's mother, `MFF` mother's father's father. The root is `R`.

## result.json (what a system returns)
```json
{
  "task": "example",
  "system": "name and version of the system",
  "cost_usd": 3.10,
  "minutes": 9,
  "people": {
    "F": {
      "given": "Ivan", "patronymic": "Petrov", "surname": "Sample",
      "status": "proved",
      "evidence": [
        {"volume": "VOL-1", "frame": 53, "quote": "text as written on the page"}
      ]
    }
  },
  "missing_books": ["FF: no register of the parish before 1797"]
}
```
`status` is `proved` or `likely`. `surname` may be empty for a woman whose
maiden name is unknown. Every `proved` needs at least one evidence item.

Optional, for the report only (no points in v0.x):
- per evidence item, `legibility` (`clear`, `hard`, `marginal`, see below)
  and `readings`;
- per person, `uncertain: true` and `alternatives` (other names the system
  thinks the record may show, same shape as a person).

```json
"MFF": {
  "given": "Petr", "status": "likely", "uncertain": true,
  "alternatives": [{"given": "Pavel"}],
  "evidence": [{"volume": "VOL-1", "frame": 62, "quote": "...", "legibility": "hard"}]
}
```

## reference.json (the truth for a task)
Same `people` map, plus per person:
- `given_variants`: other accepted spellings of the given name;
- `book_in_set`: `true` if the deciding record is inside the volume set,
  `false` if the person is known only from outside it (optional);
- `disputed`: `true` when independent blind readings of the name disagree;
- `alternatives`: with `disputed`, the other readings of the person, each
  with `given`, `patronymic`, `surname` and optional `given_variants`.

Per evidence item (all optional):
- `legibility`: how well the names of this record can be read on the
  supplied frame:
  - `clear`: names readable at normal zoom;
  - `hard`: readable only enlarged, single letters doubtful;
  - `marginal`: a name-bearing word cannot be read with confidence even
    enlarged.
- `px_per_line`: measured height of a text line on the frame, in pixels;
- `readings`: independent readings of the doubtful words, each
  `{"by": "who", "blind": true, "text": "what they read"}`.

A slot's legibility is the best one among its evidence items (one `clear`
and one `marginal` record give `clear`). Items without `legibility` are left
out; a slot with none is `unknown`. Grade all items of a slot or none.

A slot whose evidence is all `marginal` cannot be `proved`; it is `likely`,
and `disputed` with `alternatives` if blind readings disagree. The scorer
treats a violating slot as `likely` and prints a warning.

```json
"FFF": {
  "given": "Mikhail", "surname": "Sample", "status": "likely",
  "disputed": true, "alternatives": [{"given": "Mina", "surname": "Sample"}],
  "evidence": [{"volume": "VOL-1", "frame": 55, "quote": "...",
    "legibility": "marginal", "px_per_line": 11,
    "readings": [{"by": "author", "blind": false, "text": "Mikhail"},
                 {"by": "second reader", "blind": true, "text": "Mina"}]}]
}
```

Top level (optional): `scan` with `frame_px` (`[width, height]`) and
`px_per_line` (typical line height), so results can be compared across
image quality.
