"""Trains layer 3 (the small URL model) and saves ml/model.json.

Needs the extra packages: pip install -r requirements-dev.txt

    python -m ml.train                         # seed data only
    python -m ml.train --data real_urls.csv    # add real data (CSV with columns: url,label  1=phishing 0=safe)

Holds out 20% for testing and prints precision, recall and false-positive rate. Report those
real numbers in pitches - never made-up ones."""
import argparse
import csv
import json
from datetime import datetime, timezone
from pathlib import Path

from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import confusion_matrix, precision_score, recall_score
from sklearn.model_selection import train_test_split

from app.engine.features import FEATURE_NAMES, url_features
from app.engine.urls import parse

HERE = Path(__file__).resolve().parent


def export(model) -> dict:
    """The trained trees as plain lists (see app/engine/ml.py). Features never contain missing values."""
    trees = []
    for (predictor,) in model._predictors:
        n = predictor.nodes
        leaf = n["is_leaf"].astype(bool)
        trees.append([
            n["feature_idx"].tolist(),
            [0.0 if is_leaf else t for t, is_leaf in zip(n["num_threshold"].tolist(), leaf)],
            [0 if is_leaf else c for c, is_leaf in zip(n["left"].tolist(), leaf)],
            [0 if is_leaf else c for c, is_leaf in zip(n["right"].tolist(), leaf)],
            [v if is_leaf else 0.0 for v, is_leaf in zip(n["value"].tolist(), leaf)],
        ])
    return {"baseline": float(model._baseline_prediction.ravel()[0]), "trees": trees}


def load(paths: list[Path]) -> tuple[list[list[float]], list[int], list[str]]:
    X, y, sources = [], [], []
    for path in paths:
        with path.open(encoding="utf-8", errors="ignore") as f:
            for row in csv.DictReader(f):
                try:
                    X.append(url_features(parse(row["url"])))
                    y.append(int(row["label"]))
                except (KeyError, ValueError):
                    continue
        sources.append(path.name)
    return X, y, sources


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", nargs="*", default=[], help="extra CSV files with url,label")
    ap.add_argument("--no-seed", action="store_true", help="train on --data only")
    args = ap.parse_args()

    paths = ([] if args.no_seed else [HERE / "seed_urls.csv"]) + [Path(p) for p in args.data]
    X, y, sources = load(paths)
    if len(set(y)) < 2:
        raise SystemExit("Need both safe (0) and phishing (1) examples.")
    X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.2, random_state=7, stratify=y)

    model = HistGradientBoostingClassifier(max_iter=200, learning_rate=0.1, max_leaf_nodes=31, random_state=7)
    model.fit(X_tr, y_tr)

    pred = model.predict(X_te)
    tn, fp, fn, tp = confusion_matrix(y_te, pred).ravel()
    metrics = {
        "precision": round(float(precision_score(y_te, pred)), 4),
        "recall": round(float(recall_score(y_te, pred)), 4),
        "false_positive_rate": round(float(fp / max(fp + tn, 1)), 4),
        "test_size": len(y_te),
    }
    bundle = {
        **export(model),
        "features": FEATURE_NAMES,
        "version": datetime.now(timezone.utc).strftime("%Y%m%d-%H%M"),
        "trained_on": sources,
        "metrics": metrics,
    }
    (HERE / "model.json").write_text(json.dumps(bundle, separators=(",", ":")), encoding="utf-8")
    print(f"Trained on {len(y)} URLs from {sources}")
    print(f"Test metrics: {metrics}")
    if sources == ["seed_urls.csv"]:
        print("NOTE: seed data is synthetic, so these scores are optimistic. Retrain with real data (ml/README.md).")


if __name__ == "__main__":
    main()
