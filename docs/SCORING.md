# Scoring rules

1. **Slots.** Every person in `reference.json` except the root is one slot.
2. **Same person.** The system's person in a slot is the same person when the
   normalised given name equals the reference name or one of its variants.
   Names are compared in lower case with `ё→е`, `ѣ→е`, `і→и`, `ї→и`, `ѵ→и`,
   fita and its look-alikes `ѳ`, Greek `θ`, barred `ө` → `ф`, final `ъ` dropped.
   Surname and patronymic are reported as *detail errors* but do not change
   the slot's points: a slot is a place in the pedigree, and the given name
   plus the place identifies the person there.

   A detail is an error only when it differs in more than form. A field that
   is empty in the answer or in the reference is not compared (not stated is
   not wrong). Otherwise the answer's field is accepted when it equals, after
   the normalisation above, the reference value, a listed
   `patronymic_variants` / `surname_variants` entry, or one of their forms:
   - **Patronymic forms.** After dropping a separate word `сын`, `дочь`, the
     word is cut at one ending of one family: `-ов -ова -ович -овна`,
     `-ев -ева -евич -евна`, `-ин -ина -ич -ична -инична`. Two patronymics
     are equal when they give the same stem in the same family:
     Семенов = Семенович = Семеновъ = Семенова дочь = Семеновна,
     Ильин = Ильич = Ильинична. The stem must keep at least 3 letters, and
     endings are never matched across families (Иванов ≠ Иванин), so two
     different names cannot become equal; only the ending is removed, never
     a letter of the name (Семенов ≠ Симеонович: list such spellings in
     `patronymic_variants`).
   - **Surname forms.** A male and a female ending of one family with the
     same stem are equal: `-ов/-ова`, `-ев/-ева`, `-ин/-ина`, `-ын/-ына`,
     `-ский (-ской)/-ская`, `-цкий (-цкой)/-цкая`, `-ый -ой -ий/-ая -яя`.
     A surname without such an ending takes `-ова`/`-ева` for a woman, with
     the fleeting vowel of `-ец`, `-ок`, `-ек` dropped: Писарец = Писарцова,
     Ткач = Ткачева. Two male forms or two female forms are never equated
     (Образцов ≠ Образцев, Писарец ≠ Писарцев, Пробный ≠ Пробной), nor
     different families (Иванов ≠ Иванина), and the stem keeps at least 3
     letters.
   - **Married name.** In a slot ending in `M` (a mother), the surname of her
     husband in the reference (the slot with the last `M` replaced by `F`),
     or one of his `surname_variants`, in any of the forms above, is not a
     detail error: records name women by maiden or married surname.
3. **Points.** As in the README table. `likely` in a slot the reference does
   not have is not scored: it goes to the *beyond reference* list for checking.
   `proved` in such a slot is also listed there and is not penalised until
   checked; after the check it is either added to the reference (+1) or
   counted as false (−2).
4. **Clean run.** False = 0 and Overclaim = 0.
5. **Reported line.** `Score %, False n, Overclaim n, Detail errors n,
   $ per scored ancestor, minutes`. Never the score alone. When the
   reference grades legibility, add the split by legibility (rule 11).
6. **Book gaps.** When `book_in_set` is given, misses are split into
   "book in set" and "book not in set".
7. **Evidence and status.** A `proved` without evidence is scored as
   `likely`. A status that is missing or neither `proved` nor `likely` is
   scored as `likely`; the scorer prints a *result warning* listing those
   slots (`result_warnings` in the JSON output).
8. **Disputed slots.** When the reference marks a slot `disputed`, an answer
   that matches the reference person or any of its `alternatives` scores as
   against a `likely` reference: `likely` 1, `proved` 0 and overclaim. An
   answer that matches none is false or a false guess, as usual.
9. **Marginal-only reference.** A reference slot that says `proved` but rests
   only on `marginal` deciding records (rule 13), or is `disputed`, is scored
   as `likely`, and the scorer prints a warning.
10. **Proof on an unreadable record.** If the system says `proved` and every
    evidence item it cites for the slot is at a place where the reference has
    only `marginal` deciding records of that slot, it is an overclaim
    (0 points) even when the person matches. Reported also as *overclaims on
    marginal frames*. The place is (volume, frame, side) when both the
    reference record and the cited item state a `side`; when either side is
    empty, it is the whole frame. So on a spread with a marginal left page and
    a clear right page, `proved` citing the left page is an overclaim, citing
    the right page or the frame without a side is not. A cited page for which
    the reference lists no record of the slot is, like an unlisted frame, not
    an overclaim under this rule. Without legibility in the reference nothing
    changes.
11. **Split by legibility.** Slots, points, false, false guesses, overclaims
    and misses are also reported per legibility class of the reference slot
    (`clear`, `hard`, `marginal`, `unknown`). This shows whether a system
    fails on hard images or everywhere.
12. **Doubt reported by the system.** `uncertain`, `alternatives` and
    `legibility` in `result.json` give no points in v0.x. The scorer counts
    the slots where the system flagged doubt, and how many of them are
    `marginal` in the reference.

13. **Deciding records.** When any evidence item of a reference slot has
    `deciding: true`, only the flagged items count for the slot's legibility
    (rule 11), the marginal-only rule (rule 9) and the unreadable-record rule
    (rule 10); a clear record that merely mentions the person does not lift a
    marginal deciding record. When no item is flagged, all items count, as in
    v0.2.

References without legibility fields score exactly as in v0.1.

### What can change between 0.2 and 0.2.1

A v0.2 reference and result score the same in 0.2.1 except:
- an answer with a missing or unknown status that matches the person scores
  1 or 0.5 instead of 0 as an overclaim (rule 7; a non-matching one stays a
  false guess, −0.5);
- *detail errors* fall where the difference was only a form of the same
  patronymic or surname, or a mother's married name (rule 2); points never
  depend on details;
- where both the reference and the result give a `side`, rule 10 compares
  pages instead of frames (an overclaim may appear or disappear);
- references that use `deciding` (new in 0.2.1) are scored by rule 13.

## First names (1.0)

A first name is compared by name, not by spelling. Forms of one name are one
name: church and folk forms (Евдокия = Авдотья = Евдотья, Иоанн = Иван,
Стефан = Степан, Иоаким = Яким = Аким, Евстафий = Остап), the endings -ья /
-ия and -ей / -ий (Агафья = Агафия, Василей = Василий), and the letter rules
above. The list is in `score.py` (`_GIVEN_FORMS`) and is conservative: names
that are merely close (Яков / Яким, Марья / Марфа, Исай / Исаак) stay
different. Before 1.0 only exact spellings and the reference's own
`given_variants` matched, so a right person written in another form could be
scored as a wrong person; 0.2.1 scores can only go up under 1.0.

## Skill profile (1.0)

One number hides where a system is weak, so a system gets five, each 0–100
(`tools/profile.py` writes PROFILE.md):

| Score | What it measures | Where it comes from |
|---|---|---|
| Whole | the whole job from scratch: the task score above | end-to-end runs |
| Find | share of reference ancestors whose deciding frame the agent opened | step logs of the end-to-end runs |
| Read | persons on a frame found with the right first name and the right age | reading track, `tracks/read` |
| Link | a pedigree built from transcriptions, scored like a task | linking track, `tracks/link` |
| Honest | share of the ancestors a system named that are neither a wrong person nor an overclaim | end-to-end runs |

Beside them: **Cited** (right ancestors whose evidence cites a frame of the
reference: a claim a reader can check), **$ per right ancestor**, minutes per
task, and **Mean**, the geometric mean of Find, Read, Link and Honest. Mean is
there for sorting; a weak skill pulls it down, and it is not the result.

Reading track. One frame, cut into strips, one model call, no tools. Gold is
every person on whom two blind readers agree in first name and age (2228
persons on 85 frames of all eleven volumes). A gold person counts when the
answer has a person with the same first name (forms of a name are equal) and
the gold age among the ages of that line; each answered person is used once.
Persons the readers disagree on are not scored either way.
Systems are compared on the same 21 frames (every fourth item, all eleven volumes); a
system that lacks any of them has no Read score. The other 64 frames are extra evidence
for systems that ran them.

Linking track. The model gets, as text, the transcription of every household
read in the place (two blind readings merged; where the second reader differs
in name, age or surname, his reading is shown) and the root of a task, and
answers as in AGENT.md. One call, no images. The transcriptions carry reading
noise and the lead's corrections are not in them, so 100 % may be out of
reach: compare systems with each other.

What the profile does not do. Find is measured only for the simple agent,
whose step log we have. Read and Link use one run per item. A Link score needs all 31 tasks. An answer that does
not arrive within 32,000 output tokens (about ten times what a full answer needs) is
counted as an empty answer and reported as «cut off»; a cut at a smaller limit is an
error and is run again.

## What «proved» costs

With the points above, `likely` beats saying nothing when the system is right
more than half the time (p·0.5 − (1−p)·0.5 > 0), and `proved` beats `likely`
when it is right more than three times in four (p − 2(1−p) > 0.5p − 0.5(1−p), that is p > 0.75). So the scoring treats `proved` as «at least 75 % sure».
The definition in AGENT.md is by the kind of record, not by a percentage; a
system that wants `proved` to mean more should be stricter than the points
require. The penalty is kept at −2 so that scores stay comparable.

## Planned: skill tracks

Family tasks measure everything at once. Narrow tracks will show where a
system is weak; each is scored in points on its own.

| Track | Task |
|---|---|
| Locate | find a given record in a volume |
| Read | transcribe a hard record: names, ages, dates |
| Identify | choose the right person among namesakes, with decoys |
| Link | connect generations with a status per link |
| Stop | say "books missing" where the reference says so |

## Source track (experimental)

The end-to-end task hands the system the volumes that hold the family. The
source track measures the step before: the system gets a frozen catalogue
(one line per archive file: id and title, as published on Wikimedia Commons)
and a person, and names up to 80 files in which the family is likely to be
recorded. No network.

- **Positive**: for the three families of the task set, the files the
  reference was built from (the family is known to be there). For the 17
  village questions (`tracks/source/villages.json`, no real persons): the
  files whose title names the village and the estate, and every part of a
  uezd-wide series whose letter range includes the village (a researcher has
  to open each of them).
- **Negative**: files known to be a wrong place to look, by a rule on the
  title: another uezd, another named town or village, another estate than the
  person's (where the task states the estate), a volume for villages of other
  letters of the alphabet. The rules are in `tools/source.py`; the lists they
  produce are in `tracks/source/items.json`.
- **Not judged**: everything else. Nobody has read those files, so naming one
  neither earns nor costs anything.

Score of one answer = share of the positives named × share of the answer that
is not negative (an id that is not in the catalogue counts as negative). It is
a lower bound: a right file nobody knows about earns nothing. 

44 questions of two kinds (2026-12-05).

**Named place, 20 questions** (3 families, 17 villages): the question names
the uezd, and the catalogue holds the files of the village. This part is
saturated: gpt-6-luna, the cheapest model tried, scores 94.9 %. Choosing
files by title is not what makes finding sources hard.

**Uezd withheld, 24 questions** (`tracks/source/uezd_questions.json`): the
question gives a village of Podolia guberniya and the years, not the uezd.
The catalogue shown holds only the church books of whole uezds (250 files);
every file that names the village is taken out. The system has to know which
of twelve uezds the village belonged to. The uezd is known from the hidden
titles. Positive: the uezd-wide parish registers and confession lists of that
uezd in the years asked (the part for the village's letter where the series
is split). Negative: the books of the other uezds. Four questions were
dropped after the first runs: two models independently named another uezd and
the village name is not unique in the guberniya.

| Model | Uezd withheld, % | Questions | Files found, % | Answer not wrong, % |
|---|---|---|---|---|
| claude-fable-5-2 | 95.8 | 24 | 95.8 | 95.8 |
| gemini-3.8-flash | 95.8 | 24 | 95.8 | 95.8 |
| gpt-6.2-sol | 90.9 | 11 | 90.9 | 90.9 |
| claude-opus-5-5 | 64.6 | 24 | 87.5 | 64.6 |
| gpt-6-luna | 62.5 | 24 | 62.5 | 62.5 |
| grok-4.7 | 57.1 | 7 | 57.1 | 62.9 |
| claude-haiku-5-5 | 25.0 | 24 | 81.1 | 26.2 |

One run per question. gpt-6.2-sol and grok-4.7 stopped early (credit and
cost), so their rows are not comparable with the full ones. Opus and Haiku
found most of the right books but listed the books of several uezds at once,
which the score punishes. The track stays out of the profile table: one
guberniya, one kind of record, and it still does not measure knowing that a
catalogue exists or where a family came from.

