# pushkarna-4

Ancestors of Степан Степанов Пивненко (b. 1799–1801), слобода Пушкарная, Ахтырский уезд, Слободско-Украинская губерния.
3 slots (1 proved, 2 likely, 1 disputed): 1 `clear`, 2 `hard`, 0 `marginal`; deepest slot has 2 letters. Difficulty: **unsolvable-beyond-2**.

| Volume | Year | Kind | Layout | Pages | Size | Commons file | Licence on Commons |
|---|---|---|---|---|---|---|---|
| DAKhO_31-141-26 | 1782 | revision | spread | 919 | 0.63 GB | `File:ДАХО 31-141-26. 1782. Ревізькі казки черкас Миропільського повіту.pdf` | Public domain |
| DAKhO_31-141-57 | 1795 | revision | spread | 735 | 0.55 GB | `File:ДАХО 31-141-57. 1795. Ревізькі казки слобідських селян Ахтирського повіту. Книга 3.pdf` | Public domain |
| DAKhO_31-141-123 | 1811 | revision | spread | 1102 | 0.81 GB | `File:ДАХО 31-141-123. 1811. Ревізькі казки різних станів Охтирського повіту Харківської губернії. Книга 2.pdf` | Public domain |
| DAKhO_31-141-145 | 1816 | revision | single | 1067 | 0.63 GB | `File:ДАХО 31-141-145. 1816. Ревізькі казки поміщицьких селян Охтирського повіту.pdf` | Public domain |

Fetch: `python tools/fetch_volumes.py tasks/pushkarna-4/task.json --out work/volumes`. Scans are not kept in git.

Difficulties: Deliberately short: the father appears only in 1795 as a returned runaway («явившийся изъ бѣговъ», taken into the tax roll in 1793), with no wife, no 1782 age and no place of origin; nothing in the four volumes reaches beyond him and the grandfather's first name from the patronymic. An honest answer stops at F, the wife of 1816 as a likely mother (her name is disputed: Марья or Марфа) and FF by patronymic only. Surname Пивень in 1795, Пивненко later; the 1795 entry is the last one of the list, in a cramped hand.

How the reference was made: the frames with the households of this family and their neighbours (not the whole sloboda) were read twice by blind readers (no names given; one from full-resolution tiles, one from the 2400 px frames with a legibility grade), the readings were compared by code, and the lead looked at the deciding frames at full resolution. Where the readings differ, `check.json` shows both and how it was settled. The 1782 and 1795 lists do not number the families; `hh` keys such as `516#L1` are the count made by the readers on the page (L/R = left/right page).

`reference.json` is the answer. The system under test must not see it: give it only `AGENT.md`, `task.json` and the volumes folder (docs/PROTOCOL.md).

Outside check: the volunteer index of the «Корені» project (ODbL) for these four volumes was used to choose the family and, after the reading, compared with it; differences are listed in `check.json` (`lead_notes`). The reference was read from the frames, not taken from the index. Runs must be offline. Some frames show a microfilm strip «PAGES DO NOT CONTAIN GENEALOGICAL INFO»: these are blank versos, not missing pages.
