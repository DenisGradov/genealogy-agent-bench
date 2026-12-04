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
`status` is `proved` or `likely`; a missing or other status is scored as
`likely` and the scorer prints a warning. `surname` and `patronymic` may be
empty when the record does not state them (for a woman whose maiden name is
unknown, say); an empty field is not compared. Every `proved` needs at least
one evidence item.

Per evidence item, optional `side` (`left` or `right`): the page of a frame
that shows a two-page spread.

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
- `patronymic_variants`, `surname_variants`: other accepted spellings of the
  patronymic and surname (forms of one name, such as Семенов / Семеновна or
  Иванов / Иванова, need no variant: docs/SCORING.md, rule 2);
- `book_in_set`: `true` if the deciding record is inside the volume set,
  `false` if the person is known only from outside it (optional);
- `disputed`: `true` when independent blind readings of the name disagree;
- `alternatives`: with `disputed`, the other readings of the person, each
  with `given`, `patronymic`, `surname` and optional `given_variants`,
  `patronymic_variants`, `surname_variants`.

Per evidence item (all optional):
- `deciding`: `true` for a record that states the link the slot's status
  rests on (the baptism naming the parents, the list giving the father);
  `false` or absent for a record that only mentions the person (a godparent,
  a neighbour in a list). Flag the deciding records of every slot;
- `side`: `left` or `right`, as in result.json;
- `legibility`: how well the names of this record can be read on the
  supplied frame:
  - `clear`: names readable at normal zoom;
  - `hard`: readable only enlarged, single letters doubtful;
  - `marginal`: a name-bearing word cannot be read with confidence even
    enlarged.
- `px_per_line`: measured height of a text line on the frame, in pixels;
- `readings`: independent readings of the doubtful words, each
  `{"by": "who", "blind": true, "text": "what they read"}`.

A slot's legibility is the best one among its deciding evidence items (one
`clear` and one `marginal` deciding record give `clear`). When no item of the
slot is flagged `deciding: true`, all items count, as in v0.2. Items without
`legibility` are left out; a slot with none is `unknown`. Grade all items of
a slot or none.

A slot whose deciding evidence is all `marginal` cannot be `proved`; it is
`likely`, and `disputed` with `alternatives` if blind readings disagree. The scorer
treats a violating slot as `likely` and prints a warning.

```json
"FFF": {
  "given": "Mikhail", "surname": "Sample", "status": "likely",
  "disputed": true, "alternatives": [{"given": "Mina", "surname": "Sample"}],
  "evidence": [{"volume": "VOL-1", "frame": 55, "side": "left", "quote": "...",
    "deciding": true, "legibility": "marginal", "px_per_line": 11,
    "readings": [{"by": "author", "blind": false, "text": "Mikhail"},
                 {"by": "second reader", "blind": true, "text": "Mina"}]},
   {"volume": "VOL-1", "frame": 55, "side": "right", "quote": "godfather Mikhail Sample",
    "deciding": false, "legibility": "clear"}]
}
```
Here the clear right page only mentions a Mikhail as godfather; the slot
stays `marginal` because its deciding record is.
```

Top level (optional): `scan` with `frame_px` (`[width, height]`),
`px_per_line` (typical line height) and `note`, so results can be compared
across image quality.

Not scored, for readers (optional): `note` per person or at the top level,
`born` (year) per person. `R` is the root; it is never a slot.

## task.json (what a system gets)
```json
{
 "task": "ternivka-1",
 "root": {"given": "...", "patronymic": "...", "surname": "...", "born": [1826, 1828], "place": "..."},
 "questionnaire": {"ru": "...", "en": "..."},
 "frame": "frame = page number of the PDF, starting at 1",
 "volumes": [
  {"id": "DAKO_280-2-687", "year": 1834, "kind": "revision", "layout": "spread",
   "pages": 659, "commons_file": "File:....pdf", "url": "https://commons.wikimedia.org/wiki/File:...",
   "size_bytes": 844823542, "sha1": "...", "licence": "...", "notes": "..."}
 ]
}
```
`layout` is `single` (one page per frame) or `spread` (two pages per frame;
evidence gives `side`). `volumes/<id>/NNNN.jpg` is frame NNNN of volume `id`.
Every `volume` in a reference must be an `id` here.
