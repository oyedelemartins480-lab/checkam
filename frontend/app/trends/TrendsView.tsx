"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { ApiError, getTrends, type TrendItem, type Trends } from "@/lib/api";

const PERIODS = [7, 30, 90];

function Bars({ title, items, empty }: { title: string; items: TrendItem[]; empty: string }) {
  const max = Math.max(1, ...items.map((i) => i.count));
  return (
    <div>
      <h2 className="text-2xl font-bold">{title}</h2>
      {items.length === 0 ? (
        <p className="mt-3 text-ink-soft">{empty}</p>
      ) : (
        <ul className="mt-4 space-y-3">
          {items.map((i) => (
            <li key={i.key}>
              <div className="flex justify-between gap-4">
                <span className="font-bold">{i.label}</span>
                <span className="tabular-nums text-ink-soft">{i.count.toLocaleString()}</span>
              </div>
              <div className="mt-1 h-3 rounded-full bg-bubble" aria-hidden>
                <div className="h-3 rounded-full bg-danger" style={{ width: `${(i.count / max) * 100}%` }} />
              </div>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

export function TrendsView() {
  const [days, setDays] = useState(30);
  const [data, setData] = useState<Trends | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let live = true;
    getTrends(days)
      .then((d) => live && setData(d))
      .catch((e) => live && setError(e instanceof ApiError ? e.message : "Couldn't load trends."));
    return () => {
      live = false;
    };
  }, [days]);

  return (
    <div className="mt-10">
      <div role="radiogroup" aria-label="Show the last" className="inline-flex rounded-full bg-bubble p-1">
        {PERIODS.map((p) => (
          <button
            key={p}
            role="radio"
            aria-checked={days === p}
            onClick={() => { setError(null); setDays(p); }}
            className={`whitespace-nowrap rounded-full px-4 py-1.5 font-bold ${days === p ? "bg-surface shadow-sm" : "text-ink-soft"}`}
          >
            {p} days
          </button>
        ))}
      </div>

      {error && <p role="alert" className="mt-6 rounded-2xl bg-danger-tint px-5 py-3 font-bold text-danger">{error}</p>}

      {data && (
        <>
          <p className="mt-10 max-w-[40rem] font-display text-[clamp(1.6rem,4vw,2.4rem)] font-semibold leading-tight">
            {data.total_checks === 0 ? (
              <>No checks yet in this period. <Link href="/" className="text-cobalt underline underline-offset-4">Check a message</Link> to get things started.</>
            ) : (
              <>
                {data.flagged.toLocaleString()} of {data.total_checks.toLocaleString()} checks were flagged as scams or
                suspicious, and {data.confirmed_reports.toLocaleString()} reports were confirmed.
              </>
            )}
          </p>
          <div className="mt-12 grid gap-14 md:grid-cols-2">
            <Bars title="Most common scam types" items={data.by_scam_type} empty="Nothing flagged yet." />
            <Bars title="Who scammers pretend to be" items={data.by_target} empty="No impersonation spotted yet." />
            <Bars title="Web address endings they use" items={data.top_tlds} empty="Not enough data yet." />
          </div>
          <p className="mt-12 max-w-[40rem] text-ink-soft">{data.note}</p>
        </>
      )}
    </div>
  );
}
