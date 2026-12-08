import type { Metadata } from "next";
import { PageIntro } from "@/components/PageIntro";

export const metadata: Metadata = { title: "Terms of use" };

const TERMS = [
  ["Checkam gives an opinion, not a guarantee", "Checkam flags links and messages that are likely dangerous based on warning signs. It can miss scams and it can wrongly flag real websites. A “safe” result means we found no warning signs, not that a site is certainly safe."],
  ["Always protect your details", "Never share your PIN, OTP, password, BVN or card details, whatever Checkam says. If you are unsure, contact your bank or the organisation through their official number or app."],
  ["We don't call anyone a scammer", "A flag means a link or message shows signs common in scams. It is not a statement about any person or business. Website owners can ask for a review on the appeal page."],
  ["Use it fairly", "Don't send false reports, overload the service or try to get around its limits. API users must follow the rate limits and may not resell results without an agreement."],
  ["Liability", "Checkam is provided as is. To the extent the law allows, we are not responsible for losses that come from relying on a result."],
];

export default function Terms() {
  return (
    <div className="mx-auto max-w-5xl px-5 pt-12 sm:pt-16">
      <PageIntro title="Terms of use" />
      <div className="mt-10 max-w-[44rem] space-y-8">
        {TERMS.map(([h, p]) => (
          <section key={h}>
            <h2 className="text-2xl font-bold">{h}</h2>
            <p className="mt-2">{p}</p>
          </section>
        ))}
        <p className="text-sm text-ink-soft">Draft for review by a lawyer before launch. Last updated November 2026.</p>
      </div>
    </div>
  );
}
