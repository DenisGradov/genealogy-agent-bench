# cherep-3

Ancestors of Давид Якимович Галун (b. 1814–1818), село Черепашинцы, Винницкий уезд, Подольская губерния.
7 slots (3 proved, 4 likely): 2 `clear`, 5 `hard`, 0 `marginal`; deepest slot has 3 letters. Difficulty: **hard**.

| Volume | Year | Kind | Layout | Pages | Size | Commons file | Licence on Commons |
|---|---|---|---|---|---|---|---|
| DAKhmO_315-1-6816 | 1802 | confession | single | 2480 | 1.30 GB | `File:ДАХмО 315-1-6816. 1802. Сповідальні відомості православних церков Вінницького повіту.pdf` | Public domain |
| DAKhmO_315-1-7037 | 1817 | confession | single | 2341 | 1.18 GB | `File:ДАХмО 315-1-7037. 1817. Сповідальні відомості православних церков Вінницького повіту.pdf` | Public domain |
| DAKhmO_315-1-8330 | 1855 | confession | single | 3199 | 1.30 GB | `File:ДАХмО 315-1-8330. 1855. Сповідальні розписи церков Вінницького повіту.pdf` | Public domain |

Fetch: `python tools/fetch_volumes.py tasks/cherep-3/task.json --out work/volumes`. Scans are not kept in git.

Difficulties: The surname changes between lists (Гилунъ in 1802 and 1817, Галунъ in 1855) and the blind readers gave Гилюк, Гнатюк and Гицук; the root's name was read Давидъ by one and Даніилъ by the other in 1817, and father and son as Яковъ / Яковлевъ by one in 1855. The father's age runs 15, 37, 67. In 1802 the grandfather's wife is 29 with a child of 15 under «дѣти ихъ», so the grandmother is only likely. A cousin's household next door has a wife «Евдокія Якимова». The 1802 page is pale.

How the reference was made: the pages with the households of this family and their neighbours (not the whole parish) were read twice by blind readers (no names given; one from full-resolution tiles, one from the 2400 px frames with a legibility grade), the readings were compared by code, and the lead looked at the deciding frames at full resolution. Where the readings differ, `check.json` shows both and how it was settled.

`reference.json` is the answer. The system under test must not see it: give it only `AGENT.md`, `task.json` and the volumes folder (docs/PROTOCOL.md).

Outside check: the volunteer index of the «Корені» project (ODbL) for these three volumes was used to choose the family and, after the reading, compared with it; differences are listed in `check.json` (`lead_notes`). The reference was read from the frames, not taken from the index. Runs must be offline. Ages in confession lists are rough: between 1802 and 1817 the same person often gains 15 to 18 years, sometimes up to 8 more or fewer, so identity rests on names, kin and household, not on age alone.
