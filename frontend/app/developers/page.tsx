import type { Metadata } from "next";
import { PageIntro } from "@/components/PageIntro";
import { API_URL } from "@/lib/api";
import { CONTACT_EMAIL } from "@/lib/site";

export const metadata: Metadata = { title: "Checkam API" };

const REQUEST = `curl -X POST ${API_URL}/v1/check \\
  -H "Content-Type: application/json" \\
  -H "X-API-Key: YOUR_KEY" \\
  -d '{"input": "Your BVN has been suspended. Update here: https://gtbank-bvn-update.top/login", "lang": "en"}'`;

const RESPONSE = `{
  "id": "4f1c2a9b7e10",
  "mode": "message",
  "verdict": "dangerous",
  "risk_score": 94.4,
  "headline": "STOP. Checkam flagged this as likely dangerous.",
  "explanation": "It pretends to be GTBank, but it is not GTBank's official website. ...",
  "explanation_source": "template",
  "advice": "Don't enter any details. If you're worried about your account, call your bank ...",
  "scam_type": "bank_impersonation",
  "scam_type_label": "Fake bank or fintech",
  "reasons": ["It asks for your OTP, PIN, BVN or card details. ...", "..."],
  "links": [{ "url": "http://gtbank-bvn-update.top/login", "final_url": "...",
              "domain": "gtbank-bvn-update.top", "verdict": "dangerous", "redirects": 0, "reasons": ["..."] }],
  "checked_at": "2026-11-24T12:00:00+00:00",
  "lang": "en"
}`;

function Code({ children }: { children: string }) {
  return (
    <pre className="mt-3 overflow-x-auto rounded-2xl bg-ink p-5 text-[0.9rem] leading-relaxed text-[#e9ecf4]">
      <code>{children}</code>
    </pre>
  );
}

export default function Developers() {
  return (
    <div className="mx-auto max-w-5xl px-5 pt-12 sm:pt-16">
      <PageIntro title="Check links inside your own app">
        <p>
          The same engine behind Checkam, as one API call. Use it to check links in your support chat, in-app messages
          or payment notes before your customers click them.
        </p>
      </PageIntro>

      <div className="mt-12 max-w-[48rem] space-y-12">
        <section>
          <h2 className="text-2xl font-bold">Check a link or message</h2>
          <p className="mt-2 text-ink-soft">
            <code className="rounded bg-bubble px-1.5 py-0.5">POST /v1/check</code> with a link or a whole message.
            Set <code className="rounded bg-bubble px-1.5 py-0.5">lang</code> to <code className="rounded bg-bubble px-1.5 py-0.5">pcm</code> for Nigerian Pidgin.
          </p>
          <Code>{REQUEST}</Code>
          <Code>{RESPONSE}</Code>
        </section>

        <section>
          <h2 className="text-2xl font-bold">What the verdicts mean</h2>
          <dl className="mt-4 space-y-3">
            <div><dt className="inline font-bold text-danger">dangerous</dt> <dd className="inline">: block it or show a full warning. Risk score 70 or above, or on a known scam list.</dd></div>
            <div><dt className="inline font-bold text-warn">suspicious</dt> <dd className="inline">: warn the user and suggest checking with the official source. Score 35 to 69.</dd></div>
            <div><dt className="inline font-bold text-safe">safe</dt> <dd className="inline">: no warning signs found. This is not a guarantee.</dd></div>
          </dl>
        </section>

        <section>
          <h2 className="text-2xl font-bold">Limits and keys</h2>
          <ul className="mt-3 list-disc space-y-2 pl-6">
            <li>Without a key: 30 checks per minute per IP address.</li>
            <li>With an <code className="rounded bg-bubble px-1.5 py-0.5">X-API-Key</code> header: 120 checks per minute. Higher limits on request.</li>
            <li>Other endpoints: <code className="rounded bg-bubble px-1.5 py-0.5">POST /v1/report</code>, <code className="rounded bg-bubble px-1.5 py-0.5">GET /v1/trends</code>, <code className="rounded bg-bubble px-1.5 py-0.5">GET /v1/meta</code>.</li>
            <li>
              Full interactive reference:{" "}
              <a href={`${API_URL}/docs`} className="font-bold text-cobalt underline underline-offset-4">{API_URL}/docs</a>
            </li>
          </ul>
          <p className="mt-4">
            To get a key, email <a href={`mailto:${CONTACT_EMAIL}`} className="font-bold text-cobalt underline underline-offset-4">{CONTACT_EMAIL}</a> with your company name and expected volume.
          </p>
        </section>
      </div>
    </div>
  );
}
