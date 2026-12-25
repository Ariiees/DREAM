# Q3 · Does the decision transfer to other sensors?

## Table 7 predictions

The authors predicted each choice from the sensor's acquisition path. The writer then selected an encoding by comparing byte counts.

| Sensor | Author prediction | Writer choice |
|---|---|---|
| [Hesai Pandar64](../../data/hesai/README.md) | Fit projection | Fitted projection |
| [Livox Avia](../../data/livox/README.md) | Encode directly | Direct records |

The first two `prediction` cells in [table7.csv](../../results/derived/table7.csv) are blank because the [reducer](../../results/analysis/check.py#L87-L98) computes only the choices for these sensors. Use the predictions above when reading those rows. [Q4](../q4_vehicle/README.md) covers the three vehicle rows.

## Figure 7 and the expansion test

[axes.csv](../../results/raw/q3/axes.csv) tests a separate question. Can effective expansion alone predict the writer's choice? For Hesai the upper bound is below one, so expansion predicts direct coding. The writer chose projection. This explains the `miss` in `p1_score` even though the Table 7 prediction was correct.

Figure 7 counts 31 topics with fitted and direct prices for every group. The [expansion score](run.py#L71-L86) counts only rows with a decisive prediction and a recorded verdict. It agrees on 18 of 20.

## Run Q3

After [Docker and data setup](../../REPRODUCE.md#docker-environment), run `make q3 RECORDING=hesai` or `make q3 RECORDING=livox`. Use `make q3` for all inputs and `ARGS=--refit` to repeat program discovery. Budget minutes to hours per recording and space for one DREAM-Max archive.

In the printed output directory, inspect `axes.csv` and each recording's JSON for the [expansion and match measurements](prediction.py), group sizes and decisions. The summary scores the released intervals even when you rerun one recording.
