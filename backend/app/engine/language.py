"""Scam-language rules for pasted messages and call transcripts (message mode)."""
import re

from .signals import Signal

_RULES: list[tuple[str, re.Pattern, float, str, str, str | None]] = [
    ("asks_secrets",
     re.compile(r"(send|share|give|confirm|provide|enter|verify|update|tell|drop|forward).{0,40}"
                r"\b(otp|pin|password|bvn|nin|cvv|card details|card number|token|code (we|i) sent)\b"
                r"|\b(submit|reply with|type|input|fill in)\b.{0,40}\b(otp|pin|password|cvv|card details|card number)\b"
                r"|\b(otp|pin|bvn|cvv|token)\b.{0,30}(send|share|give|confirm|provide|tell)", re.I),
     60, "It asks for your OTP, PIN, BVN or card details. Banks never ask for these.",
     "E dey ask for your OTP, PIN, BVN or card details. Bank no dey ever ask for dis ones.", "bvn_nin"),
    ("account_threat",
     re.compile(r"\b(account|bvn|nin|sim|line|card|wallet)\b.{0,40}"
                r"(block|blocked|suspend|suspended|deactivat|restrict|frozen|freeze|closed|disabled|barred)", re.I),
     35, "It threatens that your account or line will be blocked to scare you into acting fast.",
     "E dey threaten say dem go block your account or line make you fear rush do am.", "bank_impersonation"),
    ("urgency",
     re.compile(r"\b(within 24 ?h(ou)?rs?|immediately|urgent(ly)?|today only|last (warning|chance)|expires? (today|soon)|"
                r"act now|right now|before midnight|as soon as possible)\b", re.I),
     15, "It pushes you to act immediately.",
     "E dey rush you make you do am sharp sharp.", None),
    ("govt_grant",
     re.compile(r"\b(cbn|fg|fgn|federal government|nigerian government|govt|government|tinubu|presidency|"
                r"ministry)\b.{0,60}\b(grant|relief|palliative|empowerment|payout|support fund|cash transfer|stipend)\b"
                r"|\b(grant|relief|palliative|empowerment)\b.{0,40}(₦|n|naira)\s?\d", re.I),
     50, "It promises free government money. Real grants are not shared through random links.",
     "E dey promise free government money. Real grant no dey come through random link.", "govt_grant"),
    ("giveaway",
     re.compile(r"\b(giveaway|you (have )?won|you('ve| have) been selected|congratulations|claim your (prize|reward|gift)|"
                r"free (data|airtime|recharge|gift)|lucky winner|promo winner)\b", re.I),
     35, "It says you've won a prize or giveaway you never entered.",
     "E talk say you win prize or giveaway wey you no enter.", "giveaway"),
    ("loan_bait",
     re.compile(r"\b(instant loan|loan (is )?approved|no collateral|without (bvn|collateral|documents)|"
                r"loan of (₦|n)?\s?\d)", re.I),
     30, "It offers a quick loan with no checks, a common trap.",
     "E dey offer quick loan without any check; na common trap be dat.", "loan"),
    ("upfront_fee",
     re.compile(r"\b(registration|processing|activation|clearance|form|application|delivery)\s+fee\b"
                r"|pay.{0,30}\b(fee|charge)\b.{0,30}\b(to|before)\b", re.I),
     30, "It asks you to pay a fee first to receive money, a job or a prize.",
     "E dey ask you to pay fee first before you go collect money, work or prize.", "job"),
    ("job_bait",
     re.compile(r"\b(work from home|job offer|we are hiring|earn (₦|n)?\s?\d[\d,]*\s?(k\b)?.{0,20}(daily|weekly|per day)|"
                r"no experience needed)\b", re.I),
     20, "It's a job offer that sounds too easy.",
     "Na job offer wey too easy to be true.", "job"),
    ("investment_bait",
     re.compile(r"\b(double your (money|investment)|guaranteed (returns?|profit)|\d{2,3}% (daily|weekly|monthly) "
                r"(profit|returns?|interest)|invest (₦|n)?\s?\d[\d,]*k?.{0,30}(get|earn|receive))", re.I),
     40, "It promises guaranteed or very high investment returns.",
     "E dey promise sure-sure or very high profit for investment.", "investment"),
    ("impersonation_call",
     re.compile(r"\b(i am|i'm|this is|calling from|na)\b.{0,30}\b(bank|customer care|efcc|police|cbn|nimc|"
                r"head office|fraud department)\b", re.I),
     25, "Someone claims to be from a bank or an agency. Hang up and call the official number yourself.",
     "Person dey claim say e come from bank or agency. Drop call, call di real number by yourself.",
     "bank_impersonation"),
]


# "Do not share your OTP with anyone" is what real banks write. Set it aside before looking for requests,
# unless it carves out an exception ("...except our agent"), which is a scammer's trick.
_SAFETY_ADVICE = re.compile(
    r"\b(do not|don'?t|don’t|never|no one should|please avoid)\s+(ever\s+)?"
    r"(share|give|send|disclose|reveal|tell|forward|provide)\b(?P<rest>[^.!?,;\n]*)", re.I)
_EXCEPTION = re.compile(r"\b(except|unless|apart from|other than|but)\b", re.I)


def _without_safety_advice(text: str) -> str:
    return _SAFETY_ADVICE.sub(lambda m: m.group(0) if _EXCEPTION.search(m.group("rest")) else " ", text)


def message_signals(text: str) -> list[Signal]:
    out = []
    text = _without_safety_advice(text or "")
    for code, pattern, weight, en, pcm, stype in _RULES:
        if pattern.search(text):
            out.append(Signal(code, weight, en, pcm, "language", scam_type=stype))
    return out
