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

## reference.json (the truth for a task)
Same `people` map, plus per person:
- `given_variants`: other accepted spellings of the given name;
- `book_in_set`: `true` if the deciding record is inside the volume set,
  `false` if the person is known only from outside it (optional).
