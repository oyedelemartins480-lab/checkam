from typing import Literal

from pydantic import BaseModel, Field

Lang = Literal["en", "pcm"]
Verdict = Literal["safe", "suspicious", "dangerous"]


class CheckRequest(BaseModel):
    input: str = Field(..., min_length=3, max_length=5000,
                       description="A link, or a whole SMS/WhatsApp message containing links.")
    lang: Lang = Field("en", description="'en' for English, 'pcm' for Nigerian Pidgin.")


class LinkOut(BaseModel):
    url: str
    final_url: str
    domain: str
    verdict: Verdict
    redirects: int
    reasons: list[str]
    saved: Literal["link", "website"] | None = Field(
        None, description="Set when a saved answer was reused instead of a full check.")
    times_checked: int = Field(0, description="Checks of this exact link on Checkam.")
    website_times_checked: int = Field(0, description="Checks of any link on this website.")
    website_first_checked: str | None = Field(None, description="Date this website was first checked (YYYY-MM-DD).")


class CheckResponse(BaseModel):
    id: str
    mode: Literal["link", "message"]
    verdict: Verdict
    risk_score: float = Field(description="0-100. For API clients; the web app does not show it to users.")
    headline: str
    explanation: str
    explanation_source: Literal["ai", "template"]
    advice: str
    scam_type: str
    scam_type_label: str
    reasons: list[str]
    links: list[LinkOut]
    checked_at: str
    lang: Lang


class ReportRequest(BaseModel):
    content: str = Field(..., min_length=3, max_length=5000, description="The link or message being reported.")
    note: str | None = Field(None, max_length=500, description="Optional: what happened, e.g. 'pretended to be my bank'.")
    scam_type: str | None = Field(None, max_length=32)


class ReportResponse(BaseModel):
    id: int
    status: str
    message: str


class AppealRequest(BaseModel):
    domain: str = Field(..., min_length=3, max_length=255)
    contact: str = Field(..., min_length=3, max_length=255, description="Email or phone for follow-up.")
    message: str = Field(..., min_length=10, max_length=2000)


class TrendItem(BaseModel):
    key: str
    label: str
    count: int


class TrendsResponse(BaseModel):
    period_days: int
    total_checks: int
    flagged: int
    confirmed_reports: int
    by_scam_type: list[TrendItem]
    by_target: list[TrendItem]
    top_tlds: list[TrendItem]
    note: str
