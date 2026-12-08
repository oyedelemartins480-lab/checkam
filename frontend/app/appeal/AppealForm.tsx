"use client";
import { useState } from "react";
import { fieldClass, labelClass, primaryButton } from "@/components/PageIntro";
import { ApiError, sendAppeal } from "@/lib/api";

export function AppealForm() {
  const [domain, setDomain] = useState("");
  const [contact, setContact] = useState("");
  const [message, setMessage] = useState("");
  const [sending, setSending] = useState(false);
  const [done, setDone] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setSending(true);
    setError(null);
    try {
      const r = await sendAppeal(domain.trim(), contact.trim(), message.trim());
      setDone(r.message);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Couldn't send your appeal. Try again.");
    } finally {
      setSending(false);
    }
  }

  if (done) {
    return (
      <div className="rounded-[28px] bg-safe-tint px-6 py-7">
        <p className="font-display text-3xl font-bold text-safe">Appeal sent.</p>
        <p className="mt-2 text-lg">{done}</p>
      </div>
    );
  }

  return (
    <form onSubmit={submit} className="space-y-7">
      <div>
        <label htmlFor="domain" className={labelClass}>Your website address</label>
        <input id="domain" required minLength={3} value={domain} onChange={(e) => setDomain(e.target.value)} placeholder="mybusiness.com.ng" className={fieldClass} />
      </div>
      <div>
        <label htmlFor="contact" className={labelClass}>Email or phone number</label>
        <input id="contact" required minLength={3} value={contact} onChange={(e) => setContact(e.target.value)} placeholder="So we can tell you the outcome" className={fieldClass} />
      </div>
      <div>
        <label htmlFor="message" className={labelClass}>Tell us about your business</label>
        <textarea id="message" required minLength={10} rows={5} value={message} onChange={(e) => setMessage(e.target.value)} placeholder="What you sell, how long the site has been up, and your CAC number if you have one" className={fieldClass} />
      </div>
      {error && <p role="alert" className="rounded-2xl bg-danger-tint px-5 py-3 font-bold text-danger">{error}</p>}
      <button type="submit" disabled={sending} className={primaryButton}>
        {sending ? "Sending appeal…" : "Send appeal"}
      </button>
    </form>
  );
}
