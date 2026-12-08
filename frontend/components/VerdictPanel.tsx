"use client";
import { useRouter } from "next/navigation";
import { useState } from "react";
import type { CheckResult, Verdict } from "@/lib/api";

const LOOK: Record<Verdict, { band: string; tint: string; text: string; word: Record<string, string> }> = {
  dangerous: { band: "bg-danger", tint: "bg-danger-tint", text: "text-danger", word: { en: "STOP.", pcm: "STOP." } },
  suspicious: { band: "bg-warn", tint: "bg-warn-tint", text: "text-warn", word: { en: "Careful.", pcm: "Shine eye." } },
  safe: { band: "bg-safe", tint: "bg-safe-tint", text: "text-safe", word: { en: "Looks safe.", pcm: "E be like say e safe." } },
};

const T = {
  en: {
    why: "Warning signs we found", whyMore: "Other warning signs", todo: "What to do now", goBack: "Go back", report: "Report this scam",
    share: "Warn others on WhatsApp", listen: "Read it to me", stop: "Stop reading", openAnyway: "Open anyway",
    openLink: "Open link", sureOpen: "Checkam flagged this link. Are you sure you want to open it?",
    linksInMsg: "Links in this message", aiNote: "Explanation written by AI from the warning signs above.",
    goesTo: "goes to",
    seen: (n: number, since: string, flagged: boolean) =>
      flagged
        ? `This website has been checked ${n.toLocaleString()} times on Checkam since ${since}. You're not the only one getting this.`
        : `This website has been checked ${n.toLocaleString()} times on Checkam since ${since}.`,
  },
  pcm: {
    why: "Warning signs wey we see", whyMore: "Other warning signs wey we see", todo: "Wetin you go do now", goBack: "Comot", report: "Report dis scam",
    share: "Warn people for WhatsApp", listen: "Read am give me", stop: "Stop to read", openAnyway: "Open am anyway",
    openLink: "Open di link", sureOpen: "Checkam flag dis link. You sure say you wan open am?",
    linksInMsg: "Links wey dey dis message", aiNote: "Na AI write dis explanation from di warning signs.",
    goesTo: "dey go",
    seen: (n: number, since: string, flagged: boolean) =>
      flagged
        ? `People don check dis website ${n.toLocaleString()} times for Checkam since ${since}. No be only you dem send am give.`
        : `People don check dis website ${n.toLocaleString()} times for Checkam since ${since}.`,
  },
};

function shareText(r: CheckResult) {
  const where = r.links[0]?.domain ? ` (${r.links[0].domain})` : "";
  if (r.verdict === "safe") return `I checked a link${where} on Checkam before opening it. Check yours: ${location.origin}`;
  return `⚠️ Checkam flagged this ${r.mode === "link" ? "link" : "message"}${where} as ${r.verdict === "dangerous" ? "likely dangerous" : "suspicious"}: ${r.scam_type_label}. Don't click it or share your details. Check any message here: ${location.origin}`;
}

export function VerdictPanel({ result, input, onReset }: { result: CheckResult; input: string; onReset: () => void }) {
  const router = useRouter();
  const [speaking, setSpeaking] = useState(false);
  const look = LOOK[result.verdict];
  const t = T[result.lang];
  const flagged = result.verdict !== "safe";
  const singleLink = result.mode === "link" ? result.links[0] : undefined;
  // Social proof: how often the riskiest website in this check has been checked by others.
  const worst = [...result.links].sort(
    (a, b) => ["safe", "suspicious", "dangerous"].indexOf(b.verdict) - ["safe", "suspicious", "dangerous"].indexOf(a.verdict),
  )[0];
  const seenLine =
    worst && worst.website_times_checked >= 2 && worst.website_first_checked
      ? t.seen(
          worst.website_times_checked,
          new Date(worst.website_first_checked + "T00:00:00Z").toLocaleDateString("en-NG", { day: "numeric", month: "short", year: "numeric", timeZone: "UTC" }),
          flagged,
        )
      : null;
  // Template explanations are built from the top reasons; don't repeat those in the list.
  const extraReasons = result.reasons.filter((r) => !result.explanation.includes(r));

  function speak() {
    if (!("speechSynthesis" in window)) return;
    if (speaking) {
      speechSynthesis.cancel();
      setSpeaking(false);
      return;
    }
    const u = new SpeechSynthesisUtterance(`${result.headline} ${result.explanation} ${result.advice}`);
    u.lang = "en-NG";
    u.rate = 0.92;
    u.onend = () => setSpeaking(false);
    setSpeaking(true);
    speechSynthesis.speak(u);
  }

  function report() {
    sessionStorage.setItem("checkam:report", JSON.stringify({ content: input, scam_type: result.scam_type }));
    router.push("/report");
  }

  function open(url: string) {
    if (flagged && !confirm(t.sureOpen)) return;
    window.open(url, "_blank", "noopener,noreferrer");
  }

  return (
    <section aria-live="polite" aria-labelledby="verdict-word" className="overflow-hidden rounded-[28px] bg-surface shadow-[0_1px_0_var(--color-line),0_24px_48px_-28px_rgba(20,33,61,0.35)]">
      <div className={`verdict-in ${look.band} px-6 pb-6 pt-7 text-white sm:px-8`}>
        <p id="verdict-word" className="font-display text-[clamp(3.2rem,13vw,6.5rem)] font-extrabold leading-[0.9] tracking-[-0.045em]">
          {look.word[result.lang]}
        </p>
        <p className="mt-3 max-w-[34ch] font-display text-xl font-semibold leading-snug sm:text-2xl">{result.headline.replace(/^(STOP\.|Be careful\.|Shine your eye\.)\s*/, "")}</p>
      </div>

      <div className="space-y-7 px-6 py-7 sm:px-8">
        {flagged && (
          <p className={`inline-flex rounded-full ${look.tint} px-3 py-1 text-[0.95rem] font-bold ${look.text}`}>
            {result.scam_type_label}
          </p>
        )}

        <div>
          <p className="max-w-[60ch] text-lg leading-relaxed">{result.explanation}</p>
          {result.explanation_source === "ai" && <p className="mt-2 text-sm text-ink-soft">{t.aiNote}</p>}
        </div>

        {seenLine && (
          <p className="flex gap-3 border-l-4 border-ink pl-4 font-bold leading-snug">{seenLine}</p>
        )}

        {flagged && extraReasons.length > 0 && (
          <div>
            <h2 className="text-xl font-semibold">{extraReasons.length < result.reasons.length ? t.whyMore : t.why}</h2>
            <ul className="mt-3 space-y-2.5">
              {extraReasons.map((r) => (
                <li key={r} className="flex gap-3">
                  <span aria-hidden className={`mt-[0.55rem] h-2 w-2 shrink-0 rounded-full ${look.band}`} />
                  <span>{r}</span>
                </li>
              ))}
            </ul>
          </div>
        )}

        <div className={`rounded-2xl ${look.tint} px-5 py-4`}>
          <h2 className="text-lg font-semibold">{t.todo}</h2>
          <p className="mt-1">{result.advice}</p>
        </div>

        {result.mode === "message" && result.links.length > 0 && (
          <div>
            <h2 className="text-lg font-semibold">{t.linksInMsg}</h2>
            <ul className="mt-2 divide-y divide-line rounded-2xl border border-line">
              {result.links.map((l) => (
                <li key={l.url} className="flex items-center justify-between gap-3 px-4 py-3">
                  <span className="min-w-0">
                    <span className="block truncate font-bold">{l.domain}</span>
                    {l.final_url !== l.url && <span className="block truncate text-sm text-ink-soft">{t.goesTo} {l.final_url}</span>}
                  </span>
                  <span className={`shrink-0 rounded-full px-2.5 py-0.5 text-sm font-bold text-white ${LOOK[l.verdict].band}`}>
                    {l.verdict === "dangerous" ? "Dangerous" : l.verdict === "suspicious" ? "Suspicious" : "Safe"}
                  </span>
                </li>
              ))}
            </ul>
          </div>
        )}

        <div className="flex flex-col gap-3 sm:flex-row sm:flex-wrap">
          <button
            onClick={onReset}
            className="min-h-14 rounded-2xl bg-ink px-7 text-lg font-bold text-white hover:bg-ink/90 sm:min-w-48"
          >
            {t.goBack}
          </button>
          <a
            href={`https://wa.me/?text=${encodeURIComponent(typeof window !== "undefined" ? shareText(result) : "")}`}
            target="_blank"
            rel="noopener noreferrer"
            className="flex min-h-14 items-center justify-center rounded-2xl border-2 border-ink px-6 font-bold hover:bg-bubble"
          >
            {t.share}
          </a>
          {flagged && (
            <button onClick={report} className="min-h-14 rounded-2xl border-2 border-line px-6 font-bold text-ink hover:border-ink">
              {t.report}
            </button>
          )}
          <button onClick={speak} className="min-h-14 rounded-2xl px-4 font-bold text-cobalt underline-offset-4 hover:underline">
            {speaking ? t.stop : t.listen}
          </button>
        </div>

        {singleLink && (
          <div className="border-t border-line pt-4">
            {flagged ? (
              <button onClick={() => open(singleLink.final_url)} className="text-sm text-ink-soft/80 underline underline-offset-4 hover:text-ink-soft">
                {t.openAnyway}
              </button>
            ) : (
              <button onClick={() => open(singleLink.final_url)} className="font-bold text-cobalt underline underline-offset-4">
                {t.openLink}: {singleLink.domain}
              </button>
            )}
          </div>
        )}
      </div>
    </section>
  );
}
