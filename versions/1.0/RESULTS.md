# Zenith 0.6 • December 30, 2026

## Neural planning

The ranker has 36 numerical inputs, one 32-unit tanh hidden layer, and one logit. Binary cross entropy, Adam, seed 60630, 60 epochs, validation-selected epoch 35. NumPy 2.3.5 and Python 3.12 were used on CPU. It predicts whether a three-number state can reach 24. This is a narrow search model. A correct mathematical witness comes from exact search.

The first attempt is preserved in first/. It put a winning move first on 191 of 796 solvable cases versus 275 for the nearest-value rule. That evaluation informed the redesign and is excluded from the new test set. The revised features include seven hand-designed measures of proximity to 24 under common arithmetic forms. This domain knowledge accounts for much of the improvement.

Training covers initial cards with maximum at most 12. Validation has maximum 13. Test has maximum 14, 15 or 16. Cards start at 1 and repetitions are allowed. Input permutations are grouped by sorted multiset. Exact rational successor triples overlapping a later partition are removed from earlier ones. There are 5,304 fitting triples, 3,978 validation triples and 24,854 held-out triples. This tests new card values under the same rules. Related arithmetic structures recur.

All 2,056 held-out four-card multisets were checked against a separate subset dynamic program. 1,415 have solutions. The other 641 were exhaustively rejected. Every returned expression was re-evaluated and checked for its input multiset. A branch is a distinct first-move state followed by exhaustive search of the remaining three numbers. Hits count solvable puzzles reached within the indicated number of branches.

| First-move strategy | 1 | 3 | 5 | Total branches including unsolvable |
|---|---:|---:|---:|---:|
| Enumeration | 284 | 743 | 883 | 25,280 |
| Nearest value to 24 | 422 | 800 | 983 | 24,201 |
| Strongest arithmetic feature alone | 1,260 | 1,387 | 1,388 | 18,266 |
| Trained network | 1,343 | 1,383 | 1,392 | 18,022 |

The network lost four cases in aggregate at budget three versus the strongest rule. It took 244 fewer branches overall. Branches have unequal costs and neural scoring adds overhead. No speedup claim is implied. Full search yields the same correctness independent of ordering.

## Other checks

The two legacy exact runs scored 150/150 and 300/300 on generated arithmetic, bounded constraints and directed paths. The logic test enumerated every subset of the eight worlds over three variables for one fixed query and validated witnesses. The API tests covered key handling, legacy profiles, 0-call routing, budget rejection, correction and abstention. The HTTP provider was a local mock. No paid inference occurred. The dashboard was checked in Chromium at widths 390 and 1280.

Ultra's general language reasoning quality has not been measured. No comparison with Astra was performed. Human evaluation or blind tests on an actually connected model would be needed. The small solver tasks cannot establish general intelligence.

## Reproduction

Run from the extracted Zenith-0.6 folder. Only training requires NumPy. For a fresh training run use a separate copy because train.py overwrites weights.json. Scores can vary slightly by numerical library.

    python3 -m unittest -v
    python3 benchmark.py
    python3 benchmark.py --seed 991 --per-family 100
    python3 evaluate.py

To retrain in the separate copy run

    python3 -m pip install numpy==2.3.5
    python3 train.py
    python3 evaluate.py

Per-case results are in evaluation.json. The original 0.5 gateway is preserved in the supplied source archive. The folder first/ preserves the unsuccessful ranker and its separate evaluation, not a second server.
