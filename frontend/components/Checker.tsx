"use client";
import { useEffect, useRef, useState } from "react";
import { ApiError, checkInput, type CheckResult, type Lang } from "@/lib/api";
import { VerdictPanel } from "./VerdictPanel";

// Real-world patterns (domains are fictional examples).
const EXAMPLES = [
  {
    from: "GTB-Alert",
    text: "Dear customer, your BVN has been suspended due to incomplete records. Update within 24 hours to avoid account block: https://gtbank-bvn-update.top/login",
  },
  {
    from: "+234 816 *** 2290",
    text: "CBN GRANT 2026: FG is paying N50,000 relief to all Nigerians. Apply before midnight here bit.ly/fg-relief-2026",
  },
  {
    from: "Mummy",
    text: "Is this real? https://www.firstbanknigeria.com/personal/",
  },
];

const COPY = {
  en: { placeholder: "Paste a link or a whole message here", check: "Check it", checking: "Checking", tryOne: "Or try a real example" },
  pcm: { placeholder: "Paste di link or di whole message for here", check: "Check am", checking: "We dey check", tryOne: "Or try one example" },
};

function readSharedCookie(): string | null {
  const m = document.cookie.match(/(?:^|; )checkam_shared=([^;]*)/);
  if (!m) return null;
  document.cookie = "checkam_shared=; Max-Age=0; path=/; SameSite=Lax";
  try {
    return decodeURIComponent(m[1]);
  } catch {
    return null;
  }
}

export function Checker() {
  const [input, setInput] = useState("");
  const [lang, setLang] = useState<Lang>("en");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<CheckResult | null>(null);
  const [checkedInput, setCheckedInput] = useState("");
  const boxRef = useRef<HTMLTextAreaElement>(null);
  const resultRef = useRef<HTMLDivElement>(null);
  const c = COPY[lang];

  async function run(text: string, l: Lang = lang) {
    const value = text.trim();
    if (value.length < 3) {
      setError(l === "pcm" ? "Paste link or message first." : "Paste a link or a message first.");
      return;
    }
    setLoading(true);
    setError(null);
    setResult(null);
    try {
      const r = await checkInput(value, l);
      setResult(r);
      setCheckedInput(value);
      requestAnimationFrame(() => resultRef.current?.scrollIntoView({ behavior: "smooth", block: "start" }));
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Something went wrong. Try again.");
    } finally {
      setLoading(false);
    }
  }

  // One-time sync from browser-only storage on mount: saved language, and content shared into
  // the app from Android's share menu (see app/share-target/route.ts). These can't be read during SSR.
  /* eslint-disable react-hooks/set-state-in-effect */
  useEffect(() => {
    try {
      const saved = localStorage.getItem("checkam:lang");
      if (saved === "pcm" || saved === "en") setLang(saved);
    } catch {}
    const shared = readSharedCookie();
    if (shared) {
      setInput(shared);
      run(shared);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);
  /* eslint-enable react-hooks/set-state-in-effect */

  function switchLang(l: Lang) {
    setLang(l);
    try {
      localStorage.setItem("checkam:lang", l);
    } catch {}
    if (result) run(checkedInput, l);
  }

  function reset() {
    setResult(null);
    setInput("");
    setError(null);
    window.scrollTo({ top: 0, behavior: "smooth" });
    setTimeout(() => boxRef.current?.focus(), 300);
  }

  async function pasteFromClipboard() {
    try {
      const text = await navigator.clipboard.readText();
      if (text) {
        setInput(text);
        run(text);
      }
    } catch {
      boxRef.current?.focus();
    }
  }

  return (
    <div>
      <form
        onSubmit={(e) => {
          e.preventDefault();
          run(input);
        }}
        className="rounded-[28px] border border-line bg-surface p-3 shadow-[0_18px_40px_-30px_rgba(20,33,61,0.45)] focus-within:border-cobalt"
      >
        <label htmlFor="check-input" className="sr-only">
          Link or message to check
        </label>
        <textarea
          id="check-input"
          ref={boxRef}
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter" && (e.metaKey || e.ctrlKey)) run(input);
          }}
          placeholder={c.placeholder}
          rows={3}
          maxLength={5000}
          className="block w-full resize-none rounded-2xl bg-transparent px-3 py-3 text-lg leading-snug placeholder:text-ink-soft/70 focus:outline-none"
        />
        <div className="flex flex-wrap items-center justify-between gap-3 px-1 pt-1">
          <div className="flex items-center gap-2">
            <div role="radiogroup" aria-label="Language" className="flex rounded-full bg-bubble p-1 text-[0.95rem]">
              {(["en", "pcm"] as Lang[]).map((l) => (
                <button
                  key={l}
                  type="button"
                  role="radio"
                  aria-checked={lang === l}
                  onClick={() => switchLang(l)}
                  className={`rounded-full px-3.5 py-1.5 font-bold ${lang === l ? "bg-surface text-ink shadow-sm" : "text-ink-soft"}`}
                >
                  {l === "en" ? "English" : "Pidgin"}
                </button>
              ))}
            </div>
            <button type="button" onClick={pasteFromClipboard} className="rounded-full px-3 py-1.5 text-[0.95rem] font-bold text-cobalt hover:bg-bubble">
              Paste
            </button>
          </div>
          <button
            type="submit"
            disabled={loading}
            className="flex min-h-12 w-full items-center justify-center gap-2 rounded-full bg-cobalt px-6 sm:w-auto text-lg font-bold text-white hover:bg-cobalt-deep disabled:opacity-80"
          >
            {loading ? (
              <>
                {c.checking}
                <span className="typing flex gap-1" aria-hidden>
                  <span className="h-1.5 w-1.5 rounded-full bg-white" />
                  <span className="h-1.5 w-1.5 rounded-full bg-white" />
                  <span className="h-1.5 w-1.5 rounded-full bg-white" />
                </span>
              </>
            ) : (
              c.check
            )}
          </button>
        </div>
      </form>

      {error && (
        <p role="alert" className="mt-4 rounded-2xl bg-danger-tint px-5 py-3 font-bold text-danger">
          {error}
        </p>
      )}

      {!result && (
        <div className="mt-10">
          <p className="text-[0.95rem] text-ink-soft">{c.tryOne}</p>
          <ul className="mt-3 space-y-3">
            {EXAMPLES.map((ex) => (
              <li key={ex.from}>
                <button
                  type="button"
                  onClick={() => {
                    setInput(ex.text);
                    run(ex.text);
                  }}
                  className="group block max-w-[34rem] text-left"
                >
                  <span className="mb-1 block pl-4 text-sm text-ink-soft">{ex.from}</span>
                  <span className="block rounded-[22px] rounded-tl-md bg-bubble px-4 py-3 leading-snug group-hover:bg-[#dfe3ee]">
                    {ex.text}
                  </span>
                </button>
              </li>
            ))}
          </ul>
        </div>
      )}

      <div ref={resultRef} className="scroll-mt-24">
        {result && (
          <div className="mt-8">
            <VerdictPanel result={result} input={checkedInput} onReset={reset} />
          </div>
        )}
      </div>
    </div>
  );
}
