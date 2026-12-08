# Layer 3: the small URL model

A gradient-boosted tree model (`HistGradientBoostingClassifier`) on 22 features of the URL text
(length, dashes, risky domain ending, lookalike brand name, bait words, entropy, `.apk`, and more;
see `app/engine/features.py`). It is about 0.5 MB and predicts in about a millisecond, with no GPU.

## What ships today

`model.joblib` is trained on `seed_urls.csv`, a **synthetic** dataset made by `make_seed.py` from
Nigerian scam patterns and real legitimate domains. Its test scores look near-perfect only because
synthetic data is easy. Don't quote them. Retrain on real data before launch.

The verdict engine caps the model's influence: on its own it can only make a link *Suspicious*,
never *Dangerous*.

## Retrain with real data

1. Get labelled URLs into a CSV with two columns, `url,label` (1 = phishing, 0 = safe):
   - **Phishing:** PhishTank (free account), OpenPhish community feed, URLhaus,
     Kaggle phishing URL datasets, plus **confirmed Checkam reports** (the most valuable data,
     because nobody else has Nigerian scam links).
   - **Safe:** the Tranco top-sites list, plus Nigerian banks, fintechs, schools, government and
     news sites.
   - Keep a separate **Nigeria-only test file** with ~200 real local scam links and ~200 real
     local safe links. That's the number to report.
2. Train:

   ```bash
   python -m ml.train --data real_urls.csv            # seed + real
   python -m ml.train --no-seed --data real_urls.csv  # real only (best once you have >5k rows)
   ```

3. Restart the API. `GET /v1/meta` shows the loaded model's version and test metrics.

## Export confirmed reports for training

```bash
sqlite3 checkam.db "select content, 1 from reports where status='confirmed'" > reported.csv
```

Each report may hold a whole message: run the links through `app.engine.urls.extract_urls` first.
Retrain monthly as reports grow.
