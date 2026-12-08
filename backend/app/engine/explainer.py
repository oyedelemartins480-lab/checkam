"""Layer 4: plain-language explanation.

With an OpenRouter key, a small LLM writes a 1-2 sentence explanation from the evidence.
Without one (or if the call fails), a template built from the top reasons is used.
The LLM only explains - it can never change the verdict."""
import logging

import httpx

from ..config import get_settings

log = logging.getLogger(__name__)

HEADLINES = {
    "en": {
        "dangerous": "STOP. Checkam flagged this as likely dangerous.",
        "suspicious": "Be careful. This looks suspicious.",
        "safe": "No scam signs found.",
    },
    "pcm": {
        "dangerous": "STOP. Checkam talk say dis one fit be scam.",
        "suspicious": "Shine your eye. Dis one no too clear.",
        "safe": "We no see any scam sign.",
    },
}

ADVICE = {
    "en": {
        "bank_impersonation": "Don't enter any details. If you're worried about your account, call your bank using the number on the back of your card.",
        "bvn_nin": "Never share your BVN, NIN, PIN or OTP with anyone. No bank or agency will ask for them through a link or a call.",
        "govt_grant": "Ignore it. Real government payments are announced on official .gov.ng websites, not through forwarded links.",
        "govt_impersonation": "Check the agency's official .gov.ng website yourself instead of using this link.",
        "giveaway": "Don't click or pay anything. Real promos don't ask you to pay or share your details to claim a prize.",
        "loan": "Only borrow from lenders registered with the CBN or FCCPC. Don't pay any fee upfront.",
        "job": "Real employers don't ask you to pay to get a job. Don't send money or your bank details.",
        "investment": "Guaranteed high returns are the main sign of a Ponzi scheme. Don't send money.",
        "malware_apk": "Don't install it. Only install apps from the Google Play Store or Apple App Store.",
        "brand_impersonation": "Go to the brand's official website or app yourself instead of using this link.",
        "generic_phishing": "Don't enter passwords, PINs or card details on this page.",
        "unknown": "Stay alert: never share your PIN, OTP or BVN, even on websites that look real.",
    },
    "pcm": {
        "bank_impersonation": "No put any detail. If you dey worry about your account, call your bank with di number wey dey back of your card.",
        "bvn_nin": "No ever give anybody your BVN, NIN, PIN or OTP. Bank or agency no go ask for am through link or call.",
        "govt_grant": "Leave am. Real government money dey announce for official .gov.ng website, no be forwarded link.",
        "govt_impersonation": "Check di agency real .gov.ng website by yourself, no use dis link.",
        "giveaway": "No click, no pay anything. Real promo no dey ask you pay money or give your details before you collect prize.",
        "loan": "Borrow only from lender wey CBN or FCCPC register. No pay any fee first.",
        "job": "Real company no dey collect money before dem give you work. No send money or bank details.",
        "investment": "If dem promise sure-sure big profit, na Ponzi sign be dat. No send money.",
        "malware_apk": "No install am. Install app only from Google Play Store or Apple App Store.",
        "brand_impersonation": "Go di brand real website or app by yourself, no use dis link.",
        "generic_phishing": "No put password, PIN or card details for dis page.",
        "unknown": "Still shine your eye: no ever give your PIN, OTP or BVN, even if di website look real.",
    },
}


def template(verdict: str, reasons: list[str], lang: str) -> str:
    if verdict == "safe":
        return {"en": "We didn't find warning signs, but stay alert and never share your PIN, OTP or BVN.",
                "pcm": "We no see warning sign, but still shine your eye; no ever give your PIN, OTP or BVN."}[lang]
    return " ".join(reasons[:2])


async def explain(client: httpx.AsyncClient, *, verdict: str, scam_type: str, reasons: list[str],
                  lang: str, destination: str | None, page_title: str | None, message: str | None) -> tuple[str, str]:
    """Returns (explanation, source) where source is 'ai' or 'template'."""
    fallback = template(verdict, reasons, lang)
    s = get_settings()
    if verdict == "safe" or not s.openrouter_api_key:
        return fallback, "template"
    language = "Nigerian Pidgin" if lang == "pcm" else "simple English"
    prompt = (
        f"You explain scam checks to everyday Nigerian phone users. Write 1-2 short sentences in {language} "
        f"explaining why this was flagged as {verdict}. Mention the most important warning sign. "
        "Do not mention scores, rules, thresholds or numbers of days. Do not say anyone 'is a scammer'; "
        "say it was flagged as likely dangerous. No greetings.\n\n"
        f"Likely scam type: {scam_type}\nEvidence: {'; '.join(reasons)}\n"
        f"Final destination: {destination or 'n/a'}\nPage title: {page_title or 'n/a'}\n"
        f"Message excerpt: {(message or '')[:500] or 'n/a'}"
    )
    try:
        r = await client.post(
            "https://openrouter.ai/api/v1/chat/completions",
            headers={"Authorization": f"Bearer {s.openrouter_api_key}"},
            json={"model": s.openrouter_model, "max_tokens": 120, "temperature": 0.2,
                  "messages": [{"role": "user", "content": prompt}]},
            timeout=6.0,
        )
        r.raise_for_status()
        text = r.json()["choices"][0]["message"]["content"].strip()
        if 10 < len(text) < 400:
            return text, "ai"
    except (httpx.HTTPError, KeyError, IndexError, ValueError) as exc:
        log.warning("Explainer failed, using template: %s", exc)
    return fallback, "template"
