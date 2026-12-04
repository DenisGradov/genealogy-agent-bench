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
