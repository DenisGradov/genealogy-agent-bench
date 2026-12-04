# Scoring rules

1. **Slots.** Every person in `reference.json` except the root is one slot.
2. **Same person.** The system's person in a slot is the same person when the
   normalised given name equals the reference name or one of its variants.
   Names are compared in lower case with `ё→е`, `ѣ→е`, `і→и`, `ї→и`, `ѵ→и`,
   fita and its look-alikes `ѳ`, Greek `θ`, barred `ө` → `ф`, final `ъ` dropped.
   Surname and patronymic are reported as *detail errors* but do not change
   the slot's points: a slot is a place in the pedigree, and the given name
   plus the place identifies the person there.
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
7. **Evidence.** A `proved` without evidence is scored as `likely`.
8. **Disputed slots.** When the reference marks a slot `disputed`, an answer
   that matches the reference person or any of its `alternatives` scores as
   against a `likely` reference: `likely` 1, `proved` 0 and overclaim. An
   answer that matches none is false or a false guess, as usual.
9. **Marginal-only reference.** A reference slot that says `proved` but rests
   only on `marginal` records, or is `disputed`, is scored as `likely`, and
   the scorer prints a warning.
10. **Proof on an unreadable record.** If the system says `proved` and every
    evidence item it cites for the slot is on a frame where the reference has
    only `marginal` records of that slot, it is an overclaim (0 points) even
    when the person matches. Reported also as *overclaims on marginal frames*.
    Without legibility in the reference nothing changes.
11. **Split by legibility.** Slots, points, false, false guesses, overclaims
    and misses are also reported per legibility class of the reference slot
    (`clear`, `hard`, `marginal`, `unknown`). This shows whether a system
    fails on hard images or everywhere.
12. **Doubt reported by the system.** `uncertain`, `alternatives` and
    `legibility` in `result.json` give no points in v0.x. The scorer counts
    the slots where the system flagged doubt, and how many of them are
    `marginal` in the reference.

References without legibility fields score exactly as in v0.1.
