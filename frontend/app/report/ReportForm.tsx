"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { fieldClass, labelClass, primaryButton } from "@/components/PageIntro";
import { ApiError, SCAM_TYPES, sendReport } from "@/lib/api";

export function ReportForm() {
  const [content, setContent] = useState("");
  const [scamType, setScamType] = useState("");
  const [note, setNote] = useState("");
  const [sending, setSending] = useState(false);
  const [done, setDone] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  // Prefilled when the user taps "Report this scam" on a result (passed in sessionStorage, not the URL).
  // One-time read of browser-only storage on mount.
  /* eslint-disable react-hooks/set-state-in-effect */
  useEffect(() => {
    try {
      const raw = sessionStorage.getItem("checkam:report");
      if (raw) {
        const { content, scam_type } = JSON.parse(raw);
        setContent(content || "");
        if (SCAM_TYPES.some((t) => t.key === scam_type)) setScamType(scam_type);
        sessionStorage.removeItem("checkam:report");
      }
    } catch {}
  }, []);
  /* eslint-enable react-hooks/set-state-in-effect */

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setSending(true);
    setError(null);
    try {
      const r = await sendReport(content.trim(), note.trim(), scamType);
      setDone(r.message);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Couldn't send the report. Try again.");
    } finally {
      setSending(false);
    }
  }

  if (done) {
    return (
      <div className="rounded-[28px] bg-safe-tint px-6 py-7">
        <p className="font-display text-3xl font-bold text-safe">Report sent.</p>
        <p className="mt-2 text-lg">{done}</p>
        <div className="mt-6 flex flex-wrap gap-4">
          <button onClick={() => { setDone(null); setContent(""); setNote(""); setScamType(""); }} className="font-bold text-cobalt underline underline-offset-4">
            Report another
          </button>
          <Link href="/" className="font-bold text-cobalt underline underline-offset-4">Check a message</Link>
        </div>
      </div>
    );
  }

  return (
    <form onSubmit={submit} className="space-y-7">
      <div>
        <label htmlFor="content" className={labelClass}>The scam link or message</label>
        <textarea
          id="content"
          required
          minLength={3}
          maxLength={5000}
          rows={5}
          value={content}
          onChange={(e) => setContent(e.target.value)}
          placeholder="Paste the full message, including the link"
          className={fieldClass}
        />
        <p className="mt-2 text-ink-soft">Remove your own name, account number or phone number before sending.</p>
      </div>
      <div>
        <label htmlFor="type" className={labelClass}>What kind of scam is it?</label>
        <select id="type" value={scamType} onChange={(e) => setScamType(e.target.value)} className={fieldClass}>
          <option value="">Not sure</option>
          {SCAM_TYPES.map((t) => (
            <option key={t.key} value={t.key}>{t.label}</option>
          ))}
        </select>
      </div>
      <div>
        <label htmlFor="note" className={labelClass}>What happened? <span className="font-normal text-ink-soft">(optional)</span></label>
        <input
          id="note"
          maxLength={500}
          value={note}
          onChange={(e) => setNote(e.target.value)}
          placeholder="e.g. They called pretending to be my bank"
          className={fieldClass}
        />
      </div>
      {error && <p role="alert" className="rounded-2xl bg-danger-tint px-5 py-3 font-bold text-danger">{error}</p>}
      <button type="submit" disabled={sending} className={primaryButton}>
        {sending ? "Sending report…" : "Send report"}
      </button>
    </form>
  );
}
