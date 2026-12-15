import type { Metadata } from "next";
import { PageIntro } from "@/components/PageIntro";
import { CONTACT_EMAIL } from "@/lib/site";

export const metadata: Metadata = { title: "Privacy" };

const SECTIONS: [string, string[]][] = [
  ["What we keep when you check something", [
    "The website name (for example gtbank-verify.xyz), a scrambled fingerprint of the link without anything after the “?”, the verdict and the scam type.",
    "We don't keep the message you pasted, the part of a link that can contain codes or phone numbers, or your IP address.",
    "You don't need an account to use Checkam.",
  ]],
  ["What we keep when you report a scam", [
    "The link or message you chose to send and your optional note, so a reviewer can check it.",
    "A scrambled version of your IP address, used only to stop people flooding us with fake reports.",
    "Confirmed scam website names are added to our block list. We never publish your message or your details.",
  ]],
  ["Checking links", [
    "To check a link, our server visits it the way a phone would. Your device doesn't, so the scam site never sees you.",
    "If AI explanations are switched on, the warning signs and a short part of the message are sent to an AI provider to write the explanation. Nothing that identifies you is sent.",
  ]],
  ["Your rights", [
    `Under the Nigeria Data Protection Act 2023 you can ask what we hold about you and ask us to delete it. Email ${CONTACT_EMAIL}.`,
  ]],
];

export default function Privacy() {
  return (
    <div className="mx-auto max-w-5xl px-5 pt-12 sm:pt-16">
      <PageIntro title="Privacy">
        <p>A scam checker you can&apos;t trust is worse than none. Here&apos;s exactly what Checkam keeps.</p>
      </PageIntro>
      <div className="mt-10 max-w-[44rem] space-y-10">
        {SECTIONS.map(([h, items]) => (
          <section key={h}>
            <h2 className="text-2xl font-bold">{h}</h2>
            <ul className="mt-3 list-disc space-y-2 pl-6">{items.map((i) => <li key={i}>{i}</li>)}</ul>
          </section>
        ))}
        <p className="text-sm text-ink-soft">Checkam is an early version. Last updated December 2026.</p>
      </div>
    </div>
  );
}
