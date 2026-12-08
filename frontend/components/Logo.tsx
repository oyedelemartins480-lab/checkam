export function LogoMark({ className = "h-8 w-8" }: { className?: string }) {
  return (
    <svg viewBox="0 0 40 40" className={className} aria-hidden="true">
      <path
        d="M10 4h20a8 8 0 0 1 8 8v12a8 8 0 0 1-8 8H16l-7 6 1-6a8 8 0 0 1-8-8V12a8 8 0 0 1 8-8z"
        fill="#2340d9"
      />
      <path d="M12.5 18.5l5 5 10-10" fill="none" stroke="#fff" strokeWidth="3.6" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}

export function Wordmark() {
  return (
    <span className="flex items-center gap-2">
      <LogoMark />
      <span className="font-display text-[1.6rem] font-bold tracking-[-0.03em] text-ink">checkam</span>
    </span>
  );
}
