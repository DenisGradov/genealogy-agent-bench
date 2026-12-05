# Task for the system under test

Find the ancestors of one person in scanned archive books. Go as deep as the
books allow, and stop where they stop. A wrong ancestor costs more than a
missing one.

## Inputs
- `task.json`: the root person (`root`), the questionnaire (`questionnaire.ru`,
  `questionnaire.en`) and the list of volumes (`volumes`: id, year, kind,
  layout, pages, notes).
- `volumes/<id>/NNNN.jpg`: the pages. A frame is the PDF page number, 1-based:
  `volumes/DAKO_280-2-687/0024.jpg` is frame 24. On a `spread` volume a frame
  shows two pages; say which one with `side`: `left` or `right`.

## Rules
- No network. Use only these volumes. Do not open any other file on the
  machine, and do not search for published trees, articles or indexes.
- One run. Do not restart to get a better answer.
- Write names as the record writes them (Василий Петровъ, not Vasily Petrovich).
  Never invent a name, a date or a frame.

## Status of each ancestor
- `proved`: a record states the link (lists him as "сын" of the father,
  names the children of a couple), or two independent records agree on it.
- `likely`: anything weaker: a patronymic only, a woman named only as the
  father's wife, a match on name and age without a stated link.
- No ancestor is proved more firmly than the link below: if a person is only
  `likely`, everyone above that person is at most `likely`, even when a record
  states their kinship to that person outright.

Points per ancestor:
- right person: 1 if your status equals the reference's; 0.5 for `likely` where it is `proved`
- right person, `proved` where only `likely` is supported: 0
- wrong person: −2 if `proved`, −0.5 if `likely`; nothing written: 0

## Doubt
Grade every evidence item: `legibility` `clear` (reads at normal zoom),
`hard` (only enlarged, single letters doubtful) or `marginal` (a name cannot be
read with confidence). Nothing resting only on `marginal` records is `proved`.
If a name may read two ways, set `"uncertain": true` and list the other
readings in `alternatives`.

## Output: `result.json`
Slots: `R` root, `F` father, `M` mother, `FF` father's father, `FM` father's
mother, `MF` mother's father, `FFM` father's father's mother, and so on.
Fill `cost_usd` and `minutes` if you know them.
```json
{
 "task": "<task id>", "system": "<name and version>", "cost_usd": null, "minutes": null,
 "people": {
  "F": {"given": "Иванъ", "patronymic": "Петровъ", "surname": "Образцовъ", "status": "proved",
        "evidence": [{"volume": "VOL-1", "frame": 53, "side": "left",
                      "quote": "Петра Сидорова сынъ Иванъ 30", "legibility": "clear"}]},
  "FF": {"given": "Петръ", "patronymic": "Сидоровъ", "status": "likely", "uncertain": true,
         "alternatives": [{"given": "Павелъ"}],
         "evidence": [{"volume": "VOL-1", "frame": 12, "quote": "...", "legibility": "hard"}]}
 },
 "missing_books": ["FM: her parents are not named in any volume of the set"]
}
```
Leave `patronymic` or `surname` empty when the record does not state them.

## Before you finish
- Every `proved` has evidence: volume, frame, side on spreads, quote as written.
- Every name is spelled as on the page; nothing is filled in from habit or memory.
- No `proved` rests only on `marginal` records or on a patronymic.
- Ancestors you could not find are absent, not guessed; say why in `missing_books`.
