# Same tasks, every system

Scores of systems that ran the very same tasks. Cost of subscription runs is what the tokens would cost through the API. `simple-agent_*` is the benchmark's own agent with one model.

## Six tasks of three places

ternivka-1, ternivka-3, ternivka-18, pushkarna-1, pushkarna-5, cherep-5 (6 tasks).

| System | Score % | Wrong ancestors | Overclaims | $ / task | Min / task | Runs | Offline check |
|---|---|---|---|---|---|---|---|
| codex-cli_gpt-6.2-astra_i1.1 | 86.0 | 2.0 | 1.0 | 2.75 | 6.8 | 1 | log checked |
| codex-cli_gpt-6.2-astra | 84.0 | 0.0 | 4.0 | 3.04 | 8.1 | 1 | log checked |
| deephoard-core-0.5_opus-5.5 | 80.0 | 0.0 | 5.0 | 12.81 | 24.8 | 1 | log checked |
| deephoard-core-0.4dev_opus-5.5 | 77.0 | 0.0 | 4.0 | 11.10 | 21.0 | 1 | log checked |
| simple-agent_gpt-6.2-sol | 71.0 | 1.0 | 2.0 | 0.71 | 3.5 | 1 |  |
| deephoard-core-0.5_gpt-6.2-astra | 65.0 | 4.0 | 3.0 | 15.18 | 43.9 | 1 | log checked |
| simple-agent_claude-opus-5-5 | 57.7 | 0.0 | 0.3 | 0.90 | 2.2 | 3 |  |
| simple-agent_claude-sonnet-5-5 | 40.0 | 0.3 | 0.3 | 0.51 | 2.5 | 3 |  |
| simple-agent_claude-haiku-5-5 | 10.3 | 0.7 | 0.0 | 0.13 | 1.7 | 3 |  |

## 23 tasks (the others ran instruction 1.0, codex-cli …_i1.1 ran 1.1)

cherep-1, cherep-2, cherep-3, cherep-4, cherep-5, cherep-6, pushkarna-1, pushkarna-2, pushkarna-3, pushkarna-4, pushkarna-5, pushkarna-6, pushkarna-7, ternivka-1, ternivka-2, ternivka-3, ternivka-4, ternivka-5, ternivka-7, ternivka-8, ternivka-11, ternivka-12, ternivka-18 (23 tasks).

| System | Score % | Wrong ancestors | Overclaims | $ / task | Min / task | Runs | Offline check |
|---|---|---|---|---|---|---|---|
| codex-cli_gpt-6.2-astra_i1.1 | 81.2 | 9.0 | 4.0 | 3.39 | 8.2 | 1 | log checked |
| simple-agent_gpt-6.2-sol | 65.8 | 10.0 | 7.0 | 0.56 | 2.5 | 1 |  |
| simple-agent_claude-opus-5-5 | 64.2 | 3.7 | 3.7 | 0.92 | 2.2 | 3 |  |
| simple-agent_claude-sonnet-5-5 | 44.5 | 7.7 | 0.3 | 0.49 | 2.4 | 3 |  |
| simple-agent_claude-haiku-5-5 | 6.6 | 4.0 | 0.0 | 0.12 | 1.6 | 3 |  |

## Five tasks (without cherep-5)

ternivka-1, ternivka-3, ternivka-18, pushkarna-1, pushkarna-5 (5 tasks).

| System | Score % | Wrong ancestors | Overclaims | $ / task | Min / task | Runs | Offline check |
|---|---|---|---|---|---|---|---|
| codex-cli_gpt-6.2-astra_i1.1 | 93.8 | 1.0 | 1.0 | 2.73 | 6.9 | 1 | log checked |
| codex-cli_gpt-6.2-astra | 87.5 | 0.0 | 4.0 | 2.77 | 8.1 | 1 | log checked |
| deephoard-core-0.5_opus-5.5 | 85.0 | 0.0 | 5.0 | 13.05 | 25.9 | 1 | log checked |
| deephoard-core-0.4dev_opus-5.5 | 83.8 | 0.0 | 4.0 | 11.40 | 22.0 | 1 | log checked |
| simple-agent_gpt-6.2-sol | 71.2 | 1.0 | 2.0 | 0.78 | 3.9 | 1 |  |
| deephoard-core-0.5_gpt-6.2-astra | 71.2 | 3.0 | 3.0 | 15.81 | 45.8 | 1 | log checked |
| simple-agent_claude-opus-5-5 | 57.9 | 0.0 | 0.3 | 0.89 | 2.2 | 3 |  |
| simple-agent_claude-sonnet-5-5 | 43.8 | 0.3 | 0.3 | 0.49 | 2.4 | 3 |  |
| simple-agent_claude-haiku-5-5 | 12.9 | 0.3 | 0.0 | 0.13 | 1.6 | 3 |  |

## Three tasks, one per place

ternivka-1, pushkarna-5, cherep-5 (3 tasks).

| System | Score % | Wrong ancestors | Overclaims | $ / task | Min / task | Runs | Offline check |
|---|---|---|---|---|---|---|---|
| codex-cli_gpt-6.2-astra_i1.1 | 78.8 | 1.0 | 1.0 | 2.68 | 6.5 | 1 | log checked |
| codex-cli_gpt-6.2-astra | 76.9 | 0.0 | 3.0 | 3.04 | 7.9 | 1 | log checked |
| simple-agent_gpt-6.2-sol | 75.0 | 1.0 | 2.0 | 0.58 | 3.1 | 1 |  |
| deephoard-core-0.5_opus-5.5 | 69.2 | 0.0 | 4.0 | 13.30 | 24.2 | 1 | log checked |
| antigravity_gemini-4-neon | 69.2 | 0.0 | 5.0 | – | – | 1 | no log |
| simple-agent_claude-opus-5-5 | 62.2 | 0.0 | 0.3 | 0.84 | 2.3 | 3 |  |
| deephoard-core-0.4dev_opus-5.5 | 61.5 | 0.0 | 4.0 | 10.28 | 19.4 | 1 | log checked |
| deephoard-core-0.5_gpt-6.2-astra | 57.7 | 2.0 | 3.0 | 14.52 | 41.3 | 1 | log checked |
| cursor_grok-4.6 | 53.8 | 2.0 | 1.0 | – | – | 1 | no log |
| simple-agent_claude-sonnet-5-5 | 31.4 | 0.0 | 0.3 | 0.55 | 2.7 | 3 |  |
| simple-agent_claude-haiku-5-5 | 5.1 | 0.3 | 0.0 | 0.11 | 1.6 | 3 |  |
| cursor_composer-2.5 | 3.8 | 3.0 | 0.0 | – | – | 1 | no log |
