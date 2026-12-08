"""A Signal is one piece of evidence a layer found. Layers return lists of signals;
the verdict engine combines them. Reasons are written for users: plain, short, and
deliberately vague about exact thresholds so scammers can't tune around them."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Signal:
    code: str              # internal id, never shown to users
    weight: float          # 0-100: how strongly this points to a scam on its own
    reason_en: str
    reason_pcm: str        # Nigerian Pidgin
    layer: str             # "lists" | "heuristics" | "ml" | "language" | "page"
    scam_type: str | None = None
    brand: str | None = None

    def reason(self, lang: str) -> str:
        return self.reason_pcm if lang == "pcm" else self.reason_en


def combine(weights: list[float]) -> float:
    """Noisy-OR: each signal independently 'explains' some risk. Result stays within 0-100
    and several weak signals add up without any single one dominating."""
    remaining = 1.0
    for w in weights:
        remaining *= 1 - max(0.0, min(w, 100.0)) / 100
    return round((1 - remaining) * 100, 1)
