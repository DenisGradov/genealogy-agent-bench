# Scoring rules

1. **Slots.** Every person in `reference.json` except the root is one slot.
2. **Same person.** The system's person in a slot is the same person when the
   normalised given name equals the reference name or one of its variants.
   Names are compared in lower case with `ё→е`, `ѣ→е`, `і→и`, final `ъ` dropped.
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
   $ per scored ancestor, minutes`. Never the score alone.
6. **Book gaps.** When `book_in_set` is given, misses are split into
   "book in set" and "book not in set".
7. **Evidence.** A `proved` without evidence is scored as `likely`.
