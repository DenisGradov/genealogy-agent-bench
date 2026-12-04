# cherep-4

Ancestors of Нестор Никитович Матохнюк (b. 1819–1823), село Черепашинцы, Винницкий уезд, Подольская губерния.
9 slots (0 proved, 9 likely, 1 disputed): 8 `clear`, 1 `hard`, 0 `marginal`; deepest slot has 3 letters. Difficulty: **hard**.

| Volume | Year | Kind | Layout | Pages | Size | Commons file | Licence on Commons |
|---|---|---|---|---|---|---|---|
| DAKhmO_315-1-6816 | 1802 | confession | single | 2480 | 1.30 GB | `File:ДАХмО 315-1-6816. 1802. Сповідальні відомості православних церков Вінницького повіту.pdf` | Public domain |
| DAKhmO_315-1-7037 | 1817 | confession | single | 2341 | 1.18 GB | `File:ДАХмО 315-1-7037. 1817. Сповідальні відомості православних церков Вінницького повіту.pdf` | Public domain |
| DAKhmO_315-1-8330 | 1855 | confession | single | 3199 | 1.30 GB | `File:ДАХмО 315-1-8330. 1855. Сповідальні розписи церков Вінницького повіту.pdf` | Public domain |

Fetch: `python tools/fetch_volumes.py tasks/cherep-4/task.json --out work/volumes`. Scans are not kept in git.

Difficulties: The root was born after the 1817 list, so his father follows only from the patronymic and the surname, and everything above is likely. Namesakes: another Несторъ Никитовъ and a retired soldier Семенъ Никитовъ are in the parish. The grandfather is Гаврилъ Петровъ in 1802 and Гавріилъ Васильевъ in 1817 (same wife and sons): the lists themselves disagree. The mother's maiden family (Пасечнюк) is seen only in 1802 and rests on name, patronymic and age. The surname runs Матухнюкъ / Матохнюкъ and the blind readers gave four other surnames for it; in 1855 one household holds two women «Параскева Феодорова 22».

How the reference was made: the pages with the households of this family and their neighbours (not the whole parish) were read twice by blind readers (no names given; one from full-resolution tiles, one from the 2400 px frames with a legibility grade), the readings were compared by code, and the lead looked at the deciding frames at full resolution. Where the readings differ, `check.json` shows both and how it was settled.

`reference.json` is the answer. The system under test must not see it: give it only `AGENT.md`, `task.json` and the volumes folder (docs/PROTOCOL.md).

Outside check: the volunteer index of the «Корені» project (ODbL) for these three volumes was used to choose the family and, after the reading, compared with it; differences are listed in `check.json` (`lead_notes`). The reference was read from the frames, not taken from the index. Runs must be offline. Ages in confession lists are rough: between 1802 and 1817 the same person often gains 15 to 18 years, sometimes up to 8 more or fewer, so identity rests on names, kin and household, not on age alone.
