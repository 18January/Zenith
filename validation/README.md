# Interval planner evaluation

These are deterministic screening tools added to the gateway. The language model, weights and chat reasoning scores have not changed. The previous Zenith 1.1 experiment used a separate Bayesian adapter. The new planners accept ordered coordinates and optional renewal states. They do not consume test outcomes or execute user code over HTTP.

## Final results

| Dataset | Faulty | 1.2 at 5 | 1.3 at 5 | 1.4 at 5 | 1.5 at 5 | 1.5 at 64 | 1.5 complete | Mean complete plan |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| New synthetic cases |400|149|204|184|186|272|400|501.57|
| Archived synthetic cases |240|158|140|143|150|207|240|218.02|
| pandas |40|30|40|38|40|40|40|107|
| NumPy |20|16|20|20|20|20|20|107|

A detection means at least one failure within the specified prefix. Complete uses up to 4,096 probes. Mean length counts all planned probes per faulty edit without early stopping. It is not measured runtime. Exhausting a finite grid that contains the seeded failures gives full detection by construction. A passing result only covers the supplied predicate on that grid. One coordinate may encode several endpoint conventions. Two distinct account states at one timestamp must be handled by the application callback if they differ. Other Starstruck checks, including storage and privacy, still require separate review.

## Reproduction

From the repository root with Python 3.12, run

    python3 -B validation/check.py

This reproduces the fresh rows with no dependencies. The final seed was drawn after the planner changes. Four groups of 100 use single-point interior faults, periodic faults, endpoint faults and renewal faults. Their upstream order follows a synthetic template. Event placement is independent of fault selection. The cases share templates and are not independent project samples. The new seed tests new draws, not unseen fault families. We used earlier pilots to tune the planner. pilot.csv predates the optional event parameter. Its seed and an earlier development seed are provided for provenance.

To also replay the original validation study, extract Starstruck-Validation.zip separately. Run its experiment.py and verify.py in the trial folder with the versions documented there. Then use

    python3 -B validation/check.py /path/to/trial/records.jsonl paired.csv

Compare stdout with results.csv. The trial inputs belong to a separate research project and are not required for fresh testing. Replays use archived Zenith orders stripped of duplicate coordinates and unrelated checks. For version 1.5 we supply the policy cancellation timestamp and the reference margins of ten for synthetic and three for library cases. One case counts once, even if several probes fail. Sixty synthetic controls and three unchanged library controls have no recorded failures. The zero control error follows from replaying their labels.

## Interpretation

The earlier Bayesian order caught 98/240 synthetic faults and 46/60 library mutants at five. The original Forge baseline caught 158/240 and 46/60. Version 1.5 improves on the Bayesian order but trails Forge by eight synthetic detections at five. The eligibility of probes changed between studies. This is a comparison of whole screening strategies, not an isolated ranking effect. Both library functions in NumPy and the pandas function were rerun in the external experiment with seeded operator replacements. They are familiar development tasks. The final results do not establish broad software generalization.

The old 14-check list could not see 71 archived synthetic faults. Those are covered only when sufficient extra probes are allowed. Version 1.3 is stronger on the fresh five-check measure. Version 1.4 also beats 1.5 on the fresh 64-check measure. Reserving a policy event can displace other useful checks. Budget comparisons should be kept alongside maximum coverage.

## One regression replay

history.txt records an additional historical source comparison for humanize.naturalsize near 10**15 bytes using integer formatting. We ran the pre-fix snapshot (local 50a9085, recorded as upstream 5455ef847853c62582bcb03092e85b042ab45ad8) and a January World local fix for issue 566 (e7f1bf4). This is not a claim about an upstream merge. The harness supplies a missing build-time version string. Four offsets failed before the fix and none after. All versions detected the issue in the first five probes. The boundary and defect were known when setting up the test. This is one regression case, not four independently discovered bugs. To repeat it with the same trusted local Git history, run python3 -B validation/history.py /path/to/humanize. This script executes trusted source from those snapshots. No third-party repository is redistributed.
