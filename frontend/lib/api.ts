// Thin client for the Checkam API (FastAPI backend).
export const API_URL = (process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000").replace(/\/$/, "");

export type Lang = "en" | "pcm";
export type Verdict = "safe" | "suspicious" | "dangerous";

export interface LinkResult {
  url: string;
  final_url: string;
  domain: string;
  verdict: Verdict;
  redirects: number;
  reasons: string[];
  saved: "link" | "website" | null;
  times_checked: number;
  website_times_checked: number;
  website_first_checked: string | null;
}

export interface CheckResult {
  id: string;
  mode: "link" | "message";
  verdict: Verdict;
  risk_score: number;
  headline: string;
  explanation: string;
  explanation_source: "ai" | "template";
  advice: string;
  scam_type: string;
  scam_type_label: string;
  reasons: string[];
  links: LinkResult[];
  checked_at: string;
  lang: Lang;
}

export interface TrendItem { key: string; label: string; count: number }
export interface Trends {
  period_days: number;
  total_checks: number;
  flagged: number;
  confirmed_reports: number;
  by_scam_type: TrendItem[];
  by_target: TrendItem[];
  top_tlds: TrendItem[];
  note: string;
}

export class ApiError extends Error {
  constructor(message: string, public status: number) {
    super(message);
  }
}

async function call<T>(path: string, init?: RequestInit): Promise<T> {
  let res: Response;
  try {
    res = await fetch(`${API_URL}${path}`, {
      ...init,
      headers: { "Content-Type": "application/json", ...(init?.headers || {}) },
    });
  } catch {
    throw new ApiError("Checkam couldn't reach the checker. Check your internet connection and try again.", 0);
  }
  if (!res.ok) {
    let detail = "Something went wrong on our side. Try again in a moment.";
    try {
      const body = await res.json();
      if (typeof body.detail === "string") detail = body.detail;
      else if (Array.isArray(body.detail)) detail = "Paste a link, or a whole message that contains one.";
    } catch {}
    throw new ApiError(detail, res.status);
  }
  return res.json() as Promise<T>;
}

export const checkInput = (input: string, lang: Lang) =>
  call<CheckResult>("/v1/check", { method: "POST", body: JSON.stringify({ input, lang }) });

export const sendReport = (content: string, note?: string, scam_type?: string) =>
  call<{ id: number; status: string; message: string }>("/v1/report", {
    method: "POST",
    body: JSON.stringify({ content, note: note || null, scam_type: scam_type || null }),
  });

export const sendAppeal = (domain: string, contact: string, message: string) =>
  call<{ id: number; status: string; message: string }>("/v1/appeal", {
    method: "POST",
    body: JSON.stringify({ domain, contact, message }),
  });

export const getTrends = (days: number) => call<Trends>(`/v1/trends?days=${days}`);

export const SCAM_TYPES: { key: string; label: string }[] = [
  { key: "bank_impersonation", label: "Fake bank or fintech" },
  { key: "bvn_nin", label: "Asking for BVN, NIN, PIN or OTP" },
  { key: "govt_grant", label: "Fake government grant" },
  { key: "giveaway", label: "Fake giveaway or promo" },
  { key: "loan", label: "Fake loan offer" },
  { key: "job", label: "Fake job or upfront fee" },
  { key: "investment", label: "Investment or Ponzi scheme" },
  { key: "malware_apk", label: "Fake app download" },
  { key: "generic_phishing", label: "Something else" },
];
