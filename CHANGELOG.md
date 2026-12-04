# Changelog

## 0.2 (2026-12-04)

- Legibility of the deciding record. Reference evidence items may carry
  `legibility` (`clear`, `hard`, `marginal`), `px_per_line` and `readings`;
  slots may be `disputed` with `alternatives`. Optional `scan` block with
  frame size and line height.
- Scoring: a disputed slot accepts the reference person or any alternative
  and is scored as `likely`; a reference `proved` resting only on marginal
  records is scored as `likely` with a warning; `proved` citing only marginal
  frames is an overclaim; results are split by legibility class.
- Results may report `legibility`, `uncertain` and `alternatives`; counted in
  the report, no points.
- Names: Greek `θ`, fita `ѳ` and barred `ө` normalise to `ф`.
- Protocol: blind second reading for every `proved`, how to grade
  legibility, scan resolution in the task description.
- References without the new fields score exactly as in 0.1.

## 0.1

- Scoring rules, scorer, protocol, invented example.
