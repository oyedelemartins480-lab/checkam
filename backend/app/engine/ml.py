"""Layer 3: the small ML model. Loads ml/model.joblib (trained by ml/train.py)."""
import logging
from functools import lru_cache
from pathlib import Path

import joblib

from .features import FEATURE_NAMES, url_features
from .signals import Signal
from .urls import ParsedUrl

log = logging.getLogger(__name__)
MODEL_PATH = Path(__file__).resolve().parents[2] / "ml" / "model.joblib"


@lru_cache
def _load():
    if not MODEL_PATH.exists():
        log.warning("ML model not found at %s - run `python -m ml.train`. Layer 3 disabled.", MODEL_PATH)
        return None
    bundle = joblib.load(MODEL_PATH)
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
    return float(b["model"].predict_proba([url_features(p)])[0][1])


def ml_signal(prob: float | None) -> Signal | None:
    # ML alone can make a link Suspicious, never Dangerous: weight is capped at 60.
    if prob is None or prob < 0.5:
        return None
    return Signal("ml_model", round(prob * 60, 1),
                  "Its address follows patterns common in scam links.",
                  "Di address resemble di way scam links dey look.", "ml")
