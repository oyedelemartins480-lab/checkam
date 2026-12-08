import Link from "next/link";
import { Wordmark } from "./Logo";

const NAV = [
  { href: "/", label: "Check", short: "Check" },
  { href: "/trends", label: "Scam trends", short: "Trends" },
  { href: "/report", label: "Report a scam", short: "Report" },
  { href: "/developers", label: "API", short: "API" },
];

export function Header() {
  return (
    <header className="border-b border-line bg-paper/90 backdrop-blur supports-[backdrop-filter]:bg-paper/75 sticky top-0 z-20">
      <div className="mx-auto flex max-w-5xl items-center justify-between gap-4 px-5 py-3">
        <Link href="/" aria-label="Checkam home">
          <Wordmark />
        </Link>
        <nav aria-label="Main" className="flex gap-0.5 text-[0.95rem] sm:gap-1">
          {NAV.slice(1).map((n) => (
            <Link
              key={n.href}
              href={n.href}
              className="whitespace-nowrap rounded-full px-2.5 py-1.5 sm:px-3 text-ink-soft hover:bg-bubble hover:text-ink"
            >
              <span className="sm:hidden">{n.short}</span>
              <span className="hidden sm:inline">{n.label}</span>
            </Link>
          ))}
        </nav>
      </div>
    </header>
  );
}

export function Footer() {
  return (
    <footer className="mt-24 border-t border-line">
      <div className="mx-auto grid max-w-5xl gap-8 px-5 py-10 sm:grid-cols-[1.4fr_1fr]">
        <div>
          <p className="font-display text-xl font-semibold">Never share your PIN, OTP or BVN.</p>
          <p className="mt-2 max-w-md text-ink-soft">
            Not with a link, not on a call, not even on a site Checkam marks safe. No Nigerian bank or agency will
            ever ask for them. Checkam can be wrong, so when in doubt, call your bank using the number on your card.
          </p>
        </div>
        <ul className="grid grid-cols-2 gap-x-6 gap-y-2 text-[0.95rem]">
          {[...NAV, { href: "/appeal", label: "Site wrongly flagged?" }, { href: "/privacy", label: "Privacy" }, { href: "/terms", label: "Terms" }].map((n) => (
            <li key={n.href}>
              <Link href={n.href} className="text-ink-soft underline-offset-4 hover:text-ink hover:underline">
                {n.label}
              </Link>
            </li>
          ))}
        </ul>
      </div>
      <p className="mx-auto max-w-5xl px-5 pb-8 text-sm text-ink-soft">Built in Lagos. © Checkam.</p>
    </footer>
  );
}
