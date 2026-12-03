# DeepHoard Bench

A benchmark for automated genealogy research on handwritten archive books
(parish registers, confession lists, revision lists of the Russian Empire).

Status: design stage. No tasks published yet.

## What is measured

A system gets a questionnaire about one person and a set of scanned volumes.
It must return ancestors, each with evidence: volume, frame, quote.

Truth is the record on the frame, not the answer of any model. A system that
finds a record missing from the reference set gets credit once the frame and
quote are verified, and the reference set grows.

## Task families (scored separately, in points)

1. Locate: find a given record in a volume.
2. Read: transcribe a hard record (names, ages, dates).
3. Identify: choose the right person among namesakes (with decoys).
4. Link: connect generations, with a status per link (proved / likely).
5. Stop: report "books missing" instead of inventing an ancestor.
6. Cost: money and time per verified ancestor.

A false ancestor costs more points than a missed one. Misses caused by a
missing book are counted apart from misses in available books.

## Data rules

Only public-domain scans and people who died before 1930. A private holdout
set is kept unpublished so that scores cannot be fitted to it.
