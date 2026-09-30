# WorkBloom machine-learning audit for the FYP documentation

Audited 30 September 2026. This note documents the existing application and saved artifacts. No model was retrained, no application source was modified, and no individual dataset records are reproduced. Counts were calculated from the local raw CSV; the saved active model was used only to reproduce the existing held-out evaluation.

## Authoritative implementation and provenance

- Active manifest: `saved_models/active_model.json`.
- Active version: `20260916T150447407352Z` (timestamp encoded by the training script: 16 September 2026, 15:04:47.407352 UTC).
- Selected estimator: **Histogram Gradient Boosting Regressor** (`sklearn.ensemble.HistGradientBoostingRegressor`). This is supervised regression, not binary/multiclass classification and not an ANN.
- Versioned bundle: `saved_models/releases/20260916T150447407352Z/model.joblib`; contains both fitted preprocessing/model pipeline and report metadata.
- Authoritative report and comparison: that release's `report.json` and `comparison.csv`. Their bytes exactly match the convenient root copies `training_report.json` and `model_comparison.csv`.
- `train.py` defines candidate selection, split protocol, evaluation and serialization. `model_pipeline.py` defines preprocessing. `predict.py` validates inputs, loads the active version and predicts. `recommendations.py` implements fixed recommendation rules.
- Dataset: `employee_burnout.csv`, SHA-256 `4b4625e42c76af605d264d42f02684604ffc990b63e3c67c3eb65c5286ef2787`. This independently calculated hash matches the active model's report and `feature_analysis.json`.
- Dataset source named by the project README and assessment screen: Kaggle, “Are Your Employees Burning Out?” at https://www.kaggle.com/datasets/blurredmachine/are-your-employees-burning-out . This source attribution is present in the repository; consult the actual publisher page before adding publisher identity, collection method, license, geography, survey instrument or dates not established by the local files.
- Recorded scikit-learn version: **1.9.0**. The active requirements pin scikit-learn 1.9.0, pandas 3.0.5, numpy 2.5.2 and joblib 1.5.3.

## Dataset inventory

The raw CSV has **22,750 rows and 9 columns**: Employee ID; Date of Joining; Gender; Company Type; WFH Setup Available; Designation; Resource Allocation; Mental Fatigue Score; Burn Rate. Employee ID and Date of Joining are excluded from the model. Employee ID is used to write the split-membership audit file, not as a predictor.

| Column | Role | Raw nonmissing count | Raw missing count | Missing after removing unlabeled rows |
|---|---|---:|---:|---:|
| Employee ID | Identifier; excluded from predictors | 22,750 | 0 | 0 |
| Date of Joining | Source metadata; excluded from predictors | 22,750 | 0 | 0 |
| Gender | Categorical predictor | 22,750 | 0 | 0 |
| Company Type | Categorical predictor | 22,750 | 0 | 0 |
| WFH Setup Available | Categorical predictor | 22,750 | 0 | 0 |
| Designation | Numeric predictor | 22,750 | 0 | 0 |
| Resource Allocation | Numeric predictor | 21,369 | 1,381 | 1,278 |
| Mental Fatigue Score | Numeric predictor | 20,633 | 2,117 | 1,945 |
| Burn Rate | Continuous target | 21,626 | 1,124 | 0 |

There are 4,160 raw rows with at least one missing value. Removing the 1,124 rows with missing Burn Rate leaves **21,626 labeled rows**; 3,036 of those rows have at least one missing input, leaving 18,590 complete-input labeled rows. Rows with missing inputs are retained and imputed by the pipeline. Raw full-row duplicate count is zero, and all 22,750 employee IDs are unique. This does **not** mean that predictors are unique: 21,626 labeled rows contain only **6,783 distinct raw predictor combinations**. There are 14,843 repeated predictor rows after the first occurrence and 2,854 repeated predictor-plus-target rows after the first occurrence. Of the predictor groups, 3,977 contain more than one distinct target value. The current training code does not delete duplicate predictor groups; it keeps their rows together across splits.

| Raw categorical column | Category | Rows |
|---|---|---:|
| Gender | Female | 11,908 |
| Gender | Male | 10,842 |
| Company Type | Service | 14,833 |
| Company Type | Product | 7,917 |
| WFH Setup Available | Yes | 12,290 |
| WFH Setup Available | No | 10,460 |

The following descriptive statistics use all available nonmissing observations in the **raw** CSV; counts therefore differ by column. They are descriptive information, not preprocessing parameters fitted using the full dataset.

| Numeric column | Observed n | Min | Q1 | Median | Q3 | Max | Mean | Sample SD |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Designation | 22,750 | 0 | 1 | 2 | 3 | 5 | 2.178725 | 1.135145 |
| Resource Allocation | 21,369 | 1 | 3 | 4 | 6 | 10 | 4.481398 | 2.047211 |
| Mental Fatigue Score | 20,633 | 0 | 4.6 | 5.9 | 7.1 | 10 | 5.728188 | 1.920839 |
| Burn Rate | 21,626 | 0 | 0.31 | 0.45 | 0.59 | 1 | 0.452005 | 0.198226 |

Exploratory Pearson correlations with Burn Rate, using pairwise available values within the labeled dataset, are Designation 0.737556, Resource Allocation 0.856278 and Mental Fatigue Score 0.944546. These are associations in this dataset, not causal effects or a measurement of the trained model's feature importance. The high Mental Fatigue association should not be described as proof of independent future prediction.

## Six-field application schema

| API field | Training column | Accepted application values | Interpretation limits |
|---|---|---|---|
| `gender` | Gender | Female, Male | Categories reflect the source dataset and limit inclusivity/generalization; no validated fairness claim. |
| `company_type` | Company Type | Product, Service | Product/service company category. |
| `wfh_setup` | WFH Setup Available | Yes, No | Availability of a work-from-home setup. |
| `designation` | Designation | Integer 0–5 inclusive | Higher codes represent higher organizational levels; no verified job-title mapping. |
| `resource_allocation` | Resource Allocation | Integer 1–10 inclusive | Dataset describes assigned working hours; daily/weekly period is not established. Do not invent a conversion. |
| `mental_fatigue` | Mental Fatigue Score | Finite numeric 0–10 inclusive | Dataset fatigue score. UI input increments by 0.1; Python inference accepts any finite value in range. |

`predict.py` trims and normalizes category strings, validates finite numbers and integer constraints, constructs a one-row DataFrame using exactly the six raw training names, and sends it through the saved pipeline. Although its `encode_employee` helper returns a manually encoded dictionary, the active inference path uses that helper for **validation only**; it does not feed that old dictionary into the model. Missing inputs can be handled during training, but all six values are required by the current app's submitted form.

## Leakage controls and split design

1. Load the raw CSV and exclude rows with missing Burn Rate.
2. Select six raw input columns as X and Burn Rate as y.
3. Compute groups with `pandas.util.hash_pandas_object(X, index=False)`. Thus identical raw predictor rows share a group, including rows with different targets. Labels do not determine groups.
4. Split groups with `GroupShuffleSplit(n_splits=1, test_size=0.2, random_state=42)`. Its 20% fraction applies to groups, so the observed row split is not exactly 80/20.
5. Keep **17,278 training rows in 5,426 groups** and **4,348 test rows in 1,357 groups**. There is zero raw-predictor group overlap.
6. Create five folds within the training partition using `GroupKFold(n_splits=5, shuffle=True, random_state=42)` and verify zero fit/validation group overlap.
7. Fit a fresh preprocessing-plus-estimator pipeline in each candidate's fold. Compute validation MAE, RMSE and R². Rank candidates using mean fold RMSE only.
8. Fit the winning pipeline on the 17,278 training rows. Evaluate this fitted pipeline on the 4,348 held-out rows and report metrics. The active artifact is this train-partition fit, not a subsequent refit on every labeled row.
9. Save the pipeline and metadata to a timestamped directory, save split membership and comparison, then atomically replace the active manifest using a temporary file.

| Fold | Fit rows | Validation rows | Fit groups | Validation groups |
|---|---:|---:|---:|---:|
| 1 | 13,951 | 3,327 | 4,340 | 1,086 |
| 2 | 13,756 | 3,522 | 4,341 | 1,085 |
| 3 | 13,679 | 3,599 | 4,341 | 1,085 |
| 4 | 13,786 | 3,492 | 4,341 | 1,085 |
| 5 | 13,940 | 3,338 | 4,341 | 1,085 |

The audit reproduced this split and confirmed that every membership entry agrees with the saved `split_membership.csv`. Do not call this an organization split, employee longitudinal split or time split: groups represent identical predictor combinations. Do not claim it removes every possible source of leakage. Source-dataset construction, label derivation, organizational structure and contemporaneous overlap between fatigue and target are not established by this code. The code protects the chosen held-out partition during the documented current selection procedure; file inspection cannot establish that no developer ever examined earlier test results.

## Preprocessing and model input dimensions

`ColumnTransformer` applies two branches:

- Categorical branch: most-frequent imputation followed by `OneHotEncoder(handle_unknown='ignore', sparse_output=False)` for Gender, Company Type and WFH Setup Available.
- Numeric branch: median imputation with `add_indicator=True`, then `StandardScaler`, for Designation, Resource Allocation and Mental Fatigue Score.

All imputation, encoding categories and scaling parameters are learned only from each fold's fit subset, and later from the final training subset. No target is imputed. The final pipeline's numeric medians are **[2.0, 4.0, 5.9]** in the preceding numeric-column order. Since Resource Allocation and Mental Fatigue have missing values in training, two missingness indicators are appended. Therefore the **active fitted model consumes 11 transformed columns**, consisting of 6 categorical dummy columns + 3 numeric columns + 2 missingness indicators. The old `saved_models/model_metadata.json` says 9 features; that is historical and must not be used for the current system.

Transformed columns: Gender_Female; Gender_Male; Company Type_Product; Company Type_Service; WFH Setup Available_No; WFH Setup Available_Yes; Designation; Resource Allocation; Mental Fatigue Score; missingindicator_Resource Allocation; missingindicator_Mental Fatigue Score. The actual transformer names prefix these with `categories__` or `numbers__`.

Numeric scaling formula: z_j = (x_j − μ_j) / σ_j, with μ_j and σ_j obtained from the training fold after median imputation; missing indicators also pass through the numeric scaler. Scaling is shared across candidates for consistent preprocessing. Histogram/tree estimators do not require standardization as a mathematical prerequisite, but the active pipeline includes it.

## Candidate configurations

The code evaluates six fixed configurations; it does **not** run GridSearchCV, RandomizedSearchCV or automated hyperparameter optimization. Parameters not listed below remain the installed scikit-learn estimator defaults.

| Candidate | Explicit configuration in `train.py` |
|---|---|
| Mean baseline | `DummyRegressor(strategy='mean')` |
| Ridge Regression | `Ridge(alpha=1.0)` |
| Random Forest | `n_estimators=160`, `min_samples_leaf=3`, `n_jobs=2`, `random_state=42` |
| Extra Trees | `n_estimators=160`, `min_samples_leaf=3`, `n_jobs=2`, `random_state=42` |
| Gradient Boosting | `n_estimators=250`, `learning_rate=0.05`, `max_depth=3`, `random_state=42` |
| Histogram Gradient Boosting | `max_iter=220`, `learning_rate=0.06`, `max_leaf_nodes=15`, `l2_regularization=2.0`, `early_stopping=False`, `random_state=42` |

Additional parameters inspected in the active Histogram Gradient Boosting object: squared-error loss, `min_samples_leaf=20`, `max_bins=255`, `max_depth=None`, `max_features=1.0`, no monotonic or interaction constraints. Its default `validation_fraction=0.1` is **not active**, because early stopping is disabled. Do not document a separate internal validation split for the selected model.

A concise mathematical explanation of gradient boosting is F_0(x) = mean(y_train), then F_m(x) = F_(m−1)(x) + η h_m(x), where each successive regression tree fits the current loss's negative gradients, and η controls each update's size. For squared-error loss, the negative gradient is proportional to residual y_i − F_(m−1)(x_i). Histogram boosting bins feature values to evaluate candidate tree splits efficiently. This high-level equation explains the model class rather than replacing the library's regularized implementation.

## Cross-validation and held-out results

Source: the active release's saved report; cross-validation was **not rerun** for documentation. Mean metrics are arithmetic means of the five fold metrics. RMSE SD is sample standard deviation across the five folds (`ddof=1`); it is not a confidence interval.

| Rank | Model | CV MAE | Mean CV RMSE | CV RMSE SD | Mean CV R² |
|---:|---|---:|---:|---:|---:|
| 1 | Histogram Gradient Boosting | 0.046600 | 0.059103 | 0.001726 | 0.909624 |
| 2 | Gradient Boosting | 0.047459 | 0.060064 | 0.001682 | 0.906667 |
| 3 | Random Forest | 0.047514 | 0.061028 | 0.002384 | 0.903529 |
| 4 | Extra Trees | 0.047561 | 0.061104 | 0.002033 | 0.903353 |
| 5 | Ridge Regression | 0.053476 | 0.070747 | 0.001662 | 0.870602 |
| 6 | Mean baseline | 0.158677 | 0.197059 | 0.004575 | −0.000657 |

The selected configuration has the lowest observed mean CV RMSE among these candidates. The small difference from ordinary Gradient Boosting does not establish statistically significant superiority; no hypothesis test is implemented.

| Selected model evaluation | Rows | MAE | RMSE | R² |
|---|---:|---:|---:|---:|
| Full held-out test partition | 4,348 | 0.047292 | 0.059867 | 0.913072 |
| Complete-input subset of that same test partition | 3,641 | 0.043083 | 0.053051 | 0.932122 |

707 held-out rows have one or more missing inputs. The complete-input result is a secondary subset evaluation and is not the headline performance for the full held-out partition. Do not compare its improved R² with the full test as though these were identical test populations.

The audit recalculated the full-test metrics using the loaded saved model and reproduced the stored values exactly: MAE 0.04729207286668829; RMSE 0.059867341885534636; R² 0.9130720586500691. No fit/retraining was performed. Its test predictions ranged from 0.0004546427 to 0.9781816469, with zero outside [0, 1] on this particular partition; that observation is not a guarantee for all future inputs.

Regression formulas for n observations:

- MAE = (1/n) Σ_i |y_i − ŷ_i|.
- MSE = (1/n) Σ_i (y_i − ŷ_i)².
- RMSE = sqrt[(1/n) Σ_i (y_i − ŷ_i)²].
- R² = 1 − [Σ_i (y_i − ŷ_i)² / Σ_i (y_i − ȳ)²].
- Mean CV RMSE = (1/5) Σ_(k=1)^5 RMSE_k.
- Sample SD of fold RMSE = sqrt[Σ_(k=1)^5 (RMSE_k − mean_RMSE)² / (5−1)].

MAE and RMSE are in Burn Rate score units. An MAE near 0.0473 means the average absolute prediction difference on this test partition is about 0.0473 on the 0–1 target scale. R² = 0.9131 is **not 91.31% classification accuracy**, not a probability of burnout, and not a clinically validated diagnostic performance value. Accuracy, confusion matrices, precision, recall, F1 and ROC-AUC are not the implemented evaluation metrics for this continuous target.

## Optional exploratory feature study already present

`analyze_features.py` and `feature_analysis.json` are an existing separate exploratory analysis. They clone the saved estimator's hyperparameters, reuse the original training partition and grouped folds, and refit preprocessing per fold while removing categorical inputs. They do not promote an alternative model, and no held-out target evaluation occurs in the study.

| Variant | Mean CV RMSE | Change from all inputs |
|---|---:|---:|
| All six raw inputs | 0.059103 | 0% |
| Remove Gender | 0.059116 | +0.022979% |
| Remove Company Type | 0.059047 | −0.094137% |
| Remove WFH Setup Available | 0.060101 | +1.689478% |
| Remove all three categorical inputs | 0.060013 | +1.540883% |

Interpretation: in this fixed internal study, removing Gender or Company Type changes mean CV RMSE very little. This supports further study of simpler input requirements, not a claim of causal irrelevance or established fairness. The original groups continue to be based on all six predictors even in ablations, so rows that become identical after a feature is removed are not necessarily grouped together. No retuning, external evaluation, uncertainty test or subgroup fairness audit is present.

The same report substitutes each categorical option into 4,348 held-out **input** rows without using test labels. Mean absolute predicted-score changes are 0.004733 for Female→Male, 0.002381 for Product→Service and 0.010125 for No→Yes WFH. These are model sensitivity measurements under artificial substitutions. They are not causal workplace effects and can involve uncommon input combinations.

## Prediction and recommendation algorithm

```text
TRAIN
  raw ← read raw CSV
  labeled ← rows where Burn Rate is observed
  X ← six raw predictor columns; y ← Burn Rate
  groups ← hashes of raw predictor rows, excluding index and target
  train, test ← grouped random split(groups, test_fraction=0.2, seed=42)
  folds ← five shuffled group folds(train, seed=42)
  for each of six candidate configurations:
      for each fold:
          fresh_pipeline ← imputation + one-hot encoding + scaling + estimator
          fit fresh_pipeline on fold training rows only
          evaluate MAE, RMSE and R² on fold validation rows
      record arithmetic mean fold metrics and sample SD of fold RMSE
  winner ← candidate with minimum mean CV RMSE
  fit winner pipeline on all training-partition rows
  evaluate selected pipeline on held-out test rows
  save fitted pipeline, report, comparison and split membership
  atomically update active_model.json

PREDICT_AND_SAVE
  require authenticated user
  validate six submitted values and ranges
  build raw one-row DataFrame using the training feature order
  read active model manifest and load/cache its versioned bundle
  under prediction lock, limit native computation to one thread
  score ← saved preprocessing/model pipeline.predict(row)
  reject non-finite score
  choose fixed recommendation rule using unrounded score
  insert inputs + unrounded score + exact recommendation text
      + model name/version + timestamp linked to signed-in account
  return saved assessment; display score rounded to two decimals
```

`predict.py` uses a process-local prediction lock and `threadpool_limits(limits=1)` to avoid inefficient native thread fan-out for single-row requests. Bundles are cached with `lru_cache(maxsize=2)` using their versioned path. The active manifest is reread, so a new version points to a different cached bundle. If the active artifact is missing, the code fails rather than silently falling back to a historical model. Every prediction stores its model version for traceability. There is no online retraining from a user's submission.

| Unrounded predicted score s | Displayed recommendation label | Implemented advice |
|---|---|---|
| s < 0 or s > 1 | Outside expected range | Review entered information before using the estimate. |
| 0 ≤ s < 0.3 | Lower score | Manageable task list, regular breaks, work/personal boundaries. |
| 0.3 ≤ s < 0.6 | Middle score | Prioritize this week's tasks, plan breaks, discuss deadlines/support if needed. |
| 0.6 ≤ s ≤ 1 | Higher score | Discuss workload/support, postpone or share nonessential tasks, protect time away from work. |

The thresholds are authored project rules, not learned thresholds, medical cut-offs or an independent recommendation ML model. The score is not clipped to [0,1]. UI display uses two decimal places, but rules and stored results use the unrounded value, so a displayed 0.30 might still be in the lower band if the underlying value is less than 0.3.

## Limitations and defensible future work

- Evaluation is internal to one available dataset. No independent organization, local/Nepalese employee sample, prospective study or external validation is demonstrated.
- The source of target scores and their construction must be established from source documentation before claiming psychological validity. Burn Rate estimation is not diagnosis or probability prediction.
- Missing targets are excluded, potentially selecting a different population. Missing inputs are statistically imputed, which cannot recover an individual's unknown true value.
- Grouping identical raw predictors reduces one specific overlap problem. It does not create organizational or temporal independence or prove absence of all leakage.
- Gender is a restricted binary dataset field. Sensitive-feature fairness, subgroup error parity and representativeness are not evaluated by the current report. Low ablation impact can motivate future removal/reassessment without falsely declaring the model unbiased.
- Resource Allocation lacks a verified daily/weekly reference period, and Designation lacks a job-title mapping. This limits real workplace interpretation and should not be solved by inventing conversions.
- Only six fixed candidate configurations were compared. Results do not establish global optimality, and candidate differences have not been tested for statistical significance.
- No prediction intervals, out-of-distribution detector, drift monitor, local explanation method, or causal intervention model is implemented.
- Recommendation bands are project-defined work-planning guidance. Neither the scores nor these bands have clinical validation.
- Model artifacts use joblib/Python serialization and should be loaded only from the project's trusted generated release files. Dependency pins match recorded training software; updating them requires validating artifact compatibility.
- Useful future work: independently sourced validation; explicit data provenance/label documentation; subgroup evaluation and input simplification; uncertainty estimates; agreed input definitions; drift/recalibration checks; deployment security and operational review. These are proposals, not implemented features.

## Historical files that must not define the final report's active architecture

| Historical artifact(s) | Why not authoritative for current deployment |
|---|---|
| `legacy/train_original.py`, `legacy/model_comparison_original.csv` | Earlier processed-data training, ordinary random train/test split and ordinary KFold; ranks models by test R². The final ANN uses test data for validation/early stopping, so these old evaluations do not have the current held-out protocol. |
| `preprocessing.py` | Creates a globally one-hot-encoded intermediate CSV before the active split strategy; no longer called by `train.py`. |
| `model_comparison_for_resource_allocation.py`, `fill_resource_allocation.py`, root `*_model.pkl` and `model_features.pkl` | Earlier supervised Resource Allocation filling experiments; active preprocessing uses fold-fit median imputation. |
| `model_comparison_for_mental_fatigue.py`, `fill_mental_fatigue.py`, root `*_model_mental.pkl`, `model_features_mental.pkl`, `model_comparison_mental.csv` | Earlier supervised Mental Fatigue filling experiments; not in active training/inference. |
| `employee_burn_clean.csv`, `employee_burnout_filled.csv`, `employee_burnout_final.csv` | Intermediate processed/filled data. Current training starts from raw `employee_burnout.csv`. |
| `saved_models/model_metadata.json` | Old 9-feature, 17,300 train / 4,326 test metadata; does not describe the active 11-transformed-feature, grouped 17,278 / 4,348 release. |
| Loose `saved_models/*.pkl`, `saved_models/ann_model.pth`, `saved_models/ann_scaler.pkl` | Legacy model artifacts. Active loader uses only the manifest's `releases/<version>/model.joblib`. |
| `ann_training_history.csv`, `model_architectures.txt`, `training_log.txt` | Historical ANN and earlier candidate run output. Do not present their epoch plots or old architecture list as the selected current model. |

Suggested report sentence: “Earlier preprocessing and neural-network experiments are preserved for development history. The implemented web application uses the versioned Histogram Gradient Boosting regression pipeline selected through grouped cross-validation, with training-fold preprocessing and a separately evaluated held-out partition.”

## Documentation verification performed

- Read the current training, preprocessing, prediction, recommendation and result-screen source code.
- Calculated dataset counts, missingness, descriptive statistics and predictor-group counts without emitting individual rows or employee IDs.
- Verified the raw CSV hash against the saved active report.
- Recreated the deterministic group split and confirmed its membership agrees exactly with the saved file and group overlap is zero.
- Loaded the saved bundle, inspected the actual transformed feature schema and model parameters, and reproduced saved full held-out metrics using predictions only.
- Verified root copies of the report and comparison match the versioned artifacts.
- Inspected, but did not rerun, existing cross-validation and feature-ablation reports.
