"""Layer 3: the small ML model. Loads ml/model.json (trained and exported by ml/train.py).

The decision trees are plain data and are walked here in pure Python, so the API doesn't need
scikit-learn, scipy or numpy. That keeps it small and quick to start on serverless hosts."""
import json
import logging
import math
from functools import lru_cache
from pathlib import Path

from .features import FEATURE_NAMES, url_features
from .signals import Signal
from .urls import ParsedUrl

log = logging.getLogger(__name__)
MODEL_PATH = Path(__file__).resolve().parents[2] / "ml" / "model.json"


@lru_cache
def _load():
    if not MODEL_PATH.exists():
        log.warning("ML model not found at %s - run `python -m ml.train`. Layer 3 disabled.", MODEL_PATH)
        return None
    bundle = json.loads(MODEL_PATH.read_text(encoding="utf-8"))
    if bundle.get("features") != FEATURE_NAMES:
        log.warning("ML model was trained on different features - retrain it. Layer 3 disabled.")
        return None
    return bundle


def model_info() -> dict:
    b = _load()
    return {"loaded": b is not None, **({k: b[k] for k in ("version", "trained_on", "metrics")} if b else {})}


def needs_support() -> bool:
    """True while the model has only seen synthetic seed data. It then rates almost any .live, .shop or .xyz
    website as a scam, so it may only back up other evidence. Retraining on real data lifts this."""
    b = _load()
    return b is not None and b.get("trained_on") == ["seed_urls.csv"]


def probability(p: ParsedUrl) -> float | None:
    """Probability (0-1) that the URL is phishing, or None if no model is loaded."""
    b = _load()
    if b is None:
        return None
    x = url_features(p)
    score = b["baseline"]
    for feature, threshold, left, right, value in b["trees"]:
        i = 0
        while left[i]:  # child 0 is the root, so 0 marks a leaf
            i = left[i] if x[feature[i]] <= threshold[i] else right[i]
        score += value[i]
    return 1 / (1 + math.exp(-score))


def ml_signal(prob: float | None) -> Signal | None:
    # ML alone can make a link Suspicious, never Dangerous: weight is capped at 60.
    if prob is None or prob < 0.5:
        return None
    return Signal("ml_model", round(prob * 60, 1),
                  "Its address follows patterns common in scam links.",
                  "Di address resemble di way scam links dey look.", "ml")
