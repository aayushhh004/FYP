"""Evaluate categorical feature ablations without replacing the app model."""
import hashlib
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.model_selection import GroupKFold, GroupShuffleSplit
from threadpoolctl import threadpool_limits

from model_pipeline import FEATURES, CATEGORICAL
from train import metrics

ROOT = Path(__file__).resolve().parent


def main():
    manifest = json.loads((ROOT / 'saved_models/active_model.json').read_text())
    bundle = joblib.load(ROOT / 'saved_models/releases' / manifest['version'] / 'model.joblib')
    saved = bundle['pipeline']
    dataset = ROOT / 'employee_burnout.csv'
    data = pd.read_csv(dataset).dropna(subset=['Burn Rate'])
    X, y = data[FEATURES], data['Burn Rate']
    groups = pd.util.hash_pandas_object(X, index=False).to_numpy()
    train, test = next(GroupShuffleSplit(n_splits=1, test_size=.2, random_state=42).split(X, y, groups))
    Xt, yt = X.iloc[train], y.iloc[train]
    folds = list(GroupKFold(n_splits=5, shuffle=True, random_state=42).split(Xt, yt, groups[train]))
    results = []
    for removed in [[], ['Gender'], ['Company Type'], ['WFH Setup Available'], CATEGORICAL]:
        label = 'All features' if not removed else 'Without ' + ', '.join(removed)
        scores = []
        for fit, valid in folds:
            pipeline = clone(saved)
            transformers = pipeline.named_steps['preprocess'].transformers
            pipeline.named_steps['preprocess'].transformers = [
                (name, transformer, [c for c in columns if c not in removed])
                for name, transformer, columns in transformers
            ]
            pipeline.fit(Xt.iloc[fit].drop(columns=removed), yt.iloc[fit])
            scores.append(metrics(yt.iloc[valid], pipeline.predict(Xt.iloc[valid].drop(columns=removed))))
        result = {'variant': label, 'removed': list(removed), 'folds': scores,
                  **{'cv_' + k: float(np.mean([s[k] for s in scores])) for k in ['mae', 'rmse', 'r2']}}
        results.append(result)
        print(label, json.dumps({k: v for k, v in result.items() if k.startswith('cv_')}), flush=True)
    for result in results:
        deltas = [s['rmse'] - b['rmse'] for s, b in zip(result['folds'], results[0]['folds'])]
        result['paired_rmse_deltas'] = deltas
        result['rmse_change_percent'] = 100 * (result['cv_rmse'] / results[0]['cv_rmse'] - 1)
    sensitivity = []
    # Only inputs from the original held-out split; no held-out target evaluation.
    reference = X.iloc[test].copy()
    for feature, options in [('Gender', ['Female', 'Male']), ('Company Type', ['Product', 'Service']),
                             ('WFH Setup Available', ['No', 'Yes'])]:
        left, right = reference.copy(), reference.copy()
        left[feature], right[feature] = options
        delta = saved.predict(right) - saved.predict(left)
        sensitivity.append({'feature': feature, 'direction': ' to '.join(options),
                            'mean_signed_change': float(delta.mean()),
                            'mean_absolute_change': float(np.abs(delta).mean()),
                            'p95_absolute_change': float(np.quantile(np.abs(delta), .95)),
                            'fraction_changed': float(np.mean(np.abs(delta) > 1e-10))})
    report = {'model_version': manifest['version'], 'dataset_sha256': hashlib.sha256(dataset.read_bytes()).hexdigest(),
              'method': 'Fixed saved-model hyperparameters; same original training split and five grouped CV folds. Preprocessing refitted within every fold. No model promotion or held-out target evaluation.',
              'train_rows': len(train), 'sensitivity_rows': len(test), 'results': results, 'sensitivity': sensitivity,
              'limitations': ['Exploratory internal validation, not causal evidence or external validation.',
                              'Groups use all six original predictors, matching the original training protocol.',
                              'Option substitutions can create combinations underrepresented in the data.',
                              'No hyperparameter retuning or fairness assessment.']}
    destination = ROOT / 'feature_analysis.json'
    destination.write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(json.dumps(sensitivity, indent=2), flush=True)
    print('Saved', destination, flush=True)


if __name__ == '__main__':
    with threadpool_limits(limits=1):
        main()
