# Zenith 1.1 • Paired CPU results

| Set | Qwen | Zenith | Base truncations | Agent truncations | Zenith model calls |
|---|---:|---:|---:|---:|---:|
| Original questions | 4/40 | 23/40 | 15 | 0 | 20 |
| Solver templates | 1/20 | 20/20 | 5 | 0 | 0 |
| Other original questions | 3/20 | 3/20 | 10 | 0 | 20 |
| GSM8K sample | 0/32 | 0/32 | 22 | 8 | 32 |

The two 20-question rows partition the original 40. All 19 additional strict matches came from template routing. On the public sample both systems missed all 32 under strict whole-response grading. See README.md for limitations and the inference budget.

The previous structured command suite passed 800/800. The 20 automated test methods passed. These are separate checks of software behavior.
