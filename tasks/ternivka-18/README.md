# ternivka-18

Ancestors of Онисим Захарьев Ярынич (b. 1821–1823), с. Терновка, Черкасский уезд, Киевская губерния.
10 slots (4 proved, 6 likely): 8 `clear`, 2 `hard`, 0 `marginal`; deepest slot has 4 letters. Difficulty: **medium**.

| Volume | Year | Kind | Layout | Pages | Size | Commons file | Licence on Commons |
|---|---|---|---|---|---|---|---|
| DAKO_280-2-63 | 1795 | revision | single | 1692 | 1.67 GB | `File:ДАКО 280-2-63. 1795. Ревізькі казки поміщицьких селян Черкаського повіту (частина 1).pdf` | PD-Ukraine; PD-scan (PD-old-assumed-expired) |
| DAKO_280-2-286 | 1811 | revision | single | 1504 | 0.79 GB | `File:ДАКО 280-2-286. 1811. Ревізькі казки поміщицьких селян Черкаського повіту. Частина 1.pdf` | PD-scan (PD-old-assumed-expired) |
| DAKO_280-2-369 | 1816 | revision | spread | 722 | 0.81 GB | `File:ДАКО 280-2-369. 1816. Ревізькі казки поміщицьких селян Черкаського повіту частина 1.pdf` | PD-Ukraine |
| DAKO_280-2-687 | 1834 | revision | spread | 659 | 0.84 GB | `File:ДАКО 280-2-687 Ревізькі казки поміщицьких селян Черкаського повіту (1834).pdf` | PD-scan (PD-old-assumed-expired) |

Fetch: `python tools/fetch_volumes.py tasks/ternivka-18/task.json --out work/volumes`. Scans are not kept in git.

Difficulties: ten slots, the deepest five generations up: in 1795 the grandfather lives as a grandson in the household of Николай Ивановъ Махиборода, aged 115, whose widowed daughter Арина is his mother, and the same entry names his wife's mother; in 1811 the family is still inside that household («прозваніемъ Ерничъ»), and the surname has a different form in each list (Ерничъ, Ярыничъ); ages of the 1795 entry are written a line off.

How the reference was made: every household of the village was read twice by blind readers (no names given; one from full-resolution tiles, one from the 2400 px frames with a legibility grade), the readings were compared by code, and the lead looked at the deciding frames at full resolution. Where the readings differ, `check.json` shows both and how it was settled.

`reference.json` is the answer. The system under test must not see it: give it only `AGENT.md`, `task.json` and the volumes folder (docs/PROTOCOL.md).

Prior work: families of this village are reconstructed from the same volumes in I. Petrova, «Генеалогія селянських родин с. Тернівка Черкаського повіту Київської губернії за матеріалами ревізійних переписів кінця XVIII – середини ХІХ ст.», *Історичні і політологічні дослідження*, 2020, № 1 (66), 16–31, doi:10.31558/2079-1828.2020.1.2. Runs must be offline. The reference was read from the frames (two blind readings and the lead's check), not taken from the article.
