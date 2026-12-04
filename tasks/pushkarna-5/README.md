# pushkarna-5

Ancestors of Герасим Осипов Котенко (b. 1804–1806), слобода Пушкарная, Ахтырский уезд, Слободско-Украинская губерния.
10 slots (2 proved, 8 likely, 1 disputed): 10 `clear`, 0 `hard`, 0 `marginal`; deepest slot has 3 letters. Difficulty: **hard**.

| Volume | Year | Kind | Layout | Pages | Size | Commons file | Licence on Commons |
|---|---|---|---|---|---|---|---|
| DAKhO_31-141-26 | 1782 | revision | spread | 919 | 0.63 GB | `File:ДАХО 31-141-26. 1782. Ревізькі казки черкас Миропільського повіту.pdf` | Public domain |
| DAKhO_31-141-57 | 1795 | revision | spread | 735 | 0.55 GB | `File:ДАХО 31-141-57. 1795. Ревізькі казки слобідських селян Ахтирського повіту. Книга 3.pdf` | Public domain |
| DAKhO_31-141-123 | 1811 | revision | spread | 1102 | 0.81 GB | `File:ДАХО 31-141-123. 1811. Ревізькі казки різних станів Охтирського повіту Харківської губернії. Книга 2.pdf` | Public domain |
| DAKhO_31-141-145 | 1816 | revision | single | 1067 | 0.63 GB | `File:ДАХО 31-141-145. 1816. Ревізькі казки поміщицьких селян Охтирського повіту.pdf` | Public domain |

Fetch: `python tools/fetch_volumes.py tasks/pushkarna-5/task.json --out work/volumes`. Scans are not kept in git.

Difficulties: Namesakes: two men called Осип Федоров Котенко live in the sloboda (born about 1760 and about 1775), each with sons, in neighbouring households; only ages tell them apart. The 1795 family of the grandfather runs over three pages. The surname is Котенко in 1782 and 1811, Потенко in 1795, and in 1816 its capital К looks like И. The mother's line can be followed into the Журавель family because the 1795 list names the bride's father and his own list names the groom, but the bride's first name differs between the two entries (Есина / Анна). The 1782 hand is hard.

How the reference was made: the frames with the households of this family and their neighbours (not the whole sloboda) were read twice by blind readers (no names given; one from full-resolution tiles, one from the 2400 px frames with a legibility grade), the readings were compared by code, and the lead looked at the deciding frames at full resolution. Where the readings differ, `check.json` shows both and how it was settled. The 1782 and 1795 lists do not number the families; `hh` keys such as `516#L1` are the count made by the readers on the page (L/R = left/right page).

`reference.json` is the answer. The system under test must not see it: give it only `AGENT.md`, `task.json` and the volumes folder (docs/PROTOCOL.md).

Outside check: the volunteer index of the «Корені» project (ODbL) for these four volumes was used to choose the family and, after the reading, compared with it; differences are listed in `check.json` (`lead_notes`). The reference was read from the frames, not taken from the index. Runs must be offline. Some frames show a microfilm strip «PAGES DO NOT CONTAIN GENEALOGICAL INFO»: these are blank versos, not missing pages.
