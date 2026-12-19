# Q3 · Does the decision transfer to other sensors?

Section 6.3, Figure 7 and Table 7 use the [cue decisions](../../results/raw/q3/axes.csv). After [fetching the inputs](../../REPRODUCE.md), run `make q3 RECORDING=hesai` or `make q3 RECORDING=livox`. The three path-test inputs use 6.12 GB. The public comparison adds 58.62 GB. Allow minutes to hours per recording and space for a Max archive.

[The runner](run.py) evaluates the recorded programs on the complete selected source, checks guarded bytes against direct coding and compares each decidable writer verdict with the recorded outcome. [Prediction code](prediction.py) counts matching words before correction. The output includes the measured X and Y, group charges, selected paths and a separate retrospective score from the recorded intervals. Excluded rows stay outside the cue denominator. `axes.csv` and the per-recording JSON files are in the reported work directory. `ARGS=--refit` enables discovery.
