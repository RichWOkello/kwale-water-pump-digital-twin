# Model evaluation

All error values use publisher source units. The comparison uses 3,542 selection rows and 7,128 holdout rows from the complete 2014–2015 weekly-volume release.

| Forecast candidate | 2014 selection MAE | 2015 test MAE | 2015 test RMSE | 2015 test R² |
| --- | ---: | ---: | ---: | ---: |
| Persistence | **1,920.27** | 3,014.33 | 5,210.43 | 0.6939 |
| Historical mean | 3,420.60 | 3,975.36 | 6,152.70 | 0.5732 |
| Linear regression | 2,302.50 | 2,942.79 | **4,769.64** | **0.7435** |
| Random Forest | 1,957.57 | **2,929.92** | 4,858.46 | 0.7339 |
| Histogram gradient boosting | 1,963.26 | 3,013.29 | 5,019.89 | 0.7159 |
| XGBoost | 1,965.63 | 2,937.75 | 4,881.74 | 0.7313 |

The pre-specified selection rule chose persistence. Random Forest led the holdout by MAE and linear regression by RMSE. Persistence directly uses the preceding reported week. The ±4,923-source-unit interval reached 81.41% holdout coverage against a 90% calibration target. The test permits use of earlier 2015 readings at each forecast origin. This design estimates performance on complete-lag rows within the reporting cohort.

[Evaluation output](../outputs/metrics.json) · [Quality audit](../outputs/data_quality.json)
