# ternivka-1

Ancestors of Trofim Grigoriev Likhochas (b. about 1827), a serf of Ternovka
(Тернівка), Cherkassy uezd, Kiev guberniya, in four revision lists, 1795–1834.
6 slots: 3 `clear`, 3 `hard`; deepest generation is the great-grandparents.

| Volume | Year | Layout | Pages | Size | Licence on Commons |
|---|---|---|---|---|---|
| DAKO_280-2-63 | 1795 | single | 1692 | 1.67 GB | PD-Ukraine, PD-scan |
| DAKO_280-2-286 | 1811 | single | 1504 | 0.79 GB | PD-scan |
| DAKO_280-2-369 | 1816 | spread | 722 | 0.81 GB | PD-Ukraine |
| DAKO_280-2-687 | 1834 | spread | 659 | 0.84 GB | PD-scan |

Fetch: `python tools/fetch_volumes.py tasks/ternivka-1/task.json --out work/volumes`.

Difficulties: the village is one of many in uezd-wide volumes; 1795 is large and its
pages are small (Commons thumbnails stop at 500 px; render from the PDF); 1834 has two
foliations (old crossed out, new = old − 8); 1811 lists men only.

`reference.json` is the answer. The system under test must not see it: give it only
`AGENT.md`, `task.json` and the volumes folder (docs/PROTOCOL.md).

Prior work: the family is reconstructed from the same volumes in I. Petrova, «Генеалогія
селянських родин с. Тернівка Черкаського повіту Київської губернії за матеріалами
ревізійних переписів кінця XVIII – середини ХІХ ст.», *Історичні і політологічні
дослідження*, 2020, № 1 (66), 16–31, doi:10.31558/2079-1828.2020.1.2. The answer is on
the web, so runs must be offline. The reference was read from the frames, not taken from it.
