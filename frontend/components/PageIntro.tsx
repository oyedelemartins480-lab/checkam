export function PageIntro({ title, children }: { title: string; children?: React.ReactNode }) {
  return (
    <div className="max-w-[44rem]">
      <h1 className="text-[clamp(2.3rem,7vw,3.8rem)] font-extrabold">{title}</h1>
      {children && <div className="mt-4 text-lg text-ink-soft">{children}</div>}
    </div>
  );
}

export const fieldClass =
  "mt-2 block w-full rounded-2xl border border-line bg-surface px-4 py-3 text-lg focus:border-cobalt focus:outline-none";
export const labelClass = "block text-lg font-bold";
export const primaryButton =
  "min-h-13 rounded-full bg-cobalt px-7 py-3 text-lg font-bold text-white hover:bg-cobalt-deep disabled:opacity-70";
