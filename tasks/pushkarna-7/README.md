# pushkarna-7

Ancestors of Семен Остапов Мартыненко (b. 1804–1806), слобода Пушкарная, Ахтырский уезд, Слободско-Украинская губерния.
5 slots (2 proved, 3 likely): 4 `clear`, 1 `hard`, 0 `marginal`; deepest slot has 3 letters. Difficulty: **medium**.

| Volume | Year | Kind | Layout | Pages | Size | Commons file | Licence on Commons |
|---|---|---|---|---|---|---|---|
| DAKhO_31-141-26 | 1782 | revision | spread | 919 | 0.63 GB | `File:ДАХО 31-141-26. 1782. Ревізькі казки черкас Миропільського повіту.pdf` | Public domain |
| DAKhO_31-141-57 | 1795 | revision | spread | 735 | 0.55 GB | `File:ДАХО 31-141-57. 1795. Ревізькі казки слобідських селян Ахтирського повіту. Книга 3.pdf` | Public domain |
| DAKhO_31-141-123 | 1811 | revision | spread | 1102 | 0.81 GB | `File:ДАХО 31-141-123. 1811. Ревізькі казки різних станів Охтирського повіту Харківської губернії. Книга 2.pdf` | Public domain |
| DAKhO_31-141-145 | 1816 | revision | single | 1067 | 0.63 GB | `File:ДАХО 31-141-145. 1816. Ревізькі казки поміщицьких селян Охтирського повіту.pdf` | Public domain |

Fetch: `python tools/fetch_volumes.py tasks/pushkarna-7/task.json --out work/volumes`. Scans are not kept in git.

Difficulties: Stepmother trap: the 1816 list calls Ульяна Афонасьева «Остапа Григорьева мать», but the 1795 list shows she is the second wife of the grandfather, and the first wife Ефросинья Тимофеева died in 1790 after all the sons were born. The father died in 1813 and the grandfather in 1809, so the root is an orphan in 1816 and no wife of the father is named anywhere. Four different layouts (1782 running list, 1795 six-column form, 1811 men only, 1816 men and women on separate frames); the 1782 hand is hard.

How the reference was made: the frames with the households of this family and their neighbours (not the whole sloboda) were read twice by blind readers (no names given; one from full-resolution tiles, one from the 2400 px frames with a legibility grade), the readings were compared by code, and the lead looked at the deciding frames at full resolution. Where the readings differ, `check.json` shows both and how it was settled. The 1782 and 1795 lists do not number the families; `hh` keys such as `516#L1` are the count made by the readers on the page (L/R = left/right page).

`reference.json` is the answer. The system under test must not see it: give it only `AGENT.md`, `task.json` and the volumes folder (docs/PROTOCOL.md).

Outside check: the volunteer index of the «Корені» project (ODbL) for these four volumes was used to choose the family and, after the reading, compared with it; differences are listed in `check.json` (`lead_notes`). The reference was read from the frames, not taken from the index. Runs must be offline. Some frames show a microfilm strip «PAGES DO NOT CONTAIN GENEALOGICAL INFO»: these are blank versos, not missing pages.
