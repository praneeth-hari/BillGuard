# False alarms

Current result: **no false alarms on overcharge flags.** This is from the 9 December 2026 run on the 108-bill synthetic `full` set, the same run as [`latest.md`](latest.md). All figures are for synthetic bills.

| Measure | Result |
|---|---:|
| False alarms on clean bills | 0 / 9 (0.0%) |
| Overall false-alarm share | 0 / 64 (0.0%) |
| Overcharge flags: true positives | 48 |
| Overcharge flags: false positives | 0 |
| Overcharge precision | 1.000 |

Review flags (`review`) and "couldn't verify" are not accusations and are not counted as false alarms.

## One thing that is not a clean zero

The `generic_saving` check is **information only** ("a cheaper generic may exist"), not an overcharge claim. On this set it made 4 wrong suggestions (precision 0.200, recall 0.333; see the "Generic Saving Check" table in [`latest.md`](latest.md)). It is reported separately for that reason and does not affect the overcharge precision above.

## Earlier version of this file

An earlier version (1 December 2026) listed 8 false alarms. It came from an early run, before the reading improvements, the second OCR reader and the rebuilt test bills, and those results no longer reproduce. The old analysis is in the git history of this file.

To regenerate the current figures, run `python -m eval.run_eval --set full`. The results are written to `latest.md`.
