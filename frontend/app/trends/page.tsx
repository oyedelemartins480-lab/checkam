import type { Metadata } from "next";
import { PageIntro } from "@/components/PageIntro";
import { TrendsView } from "./TrendsView";

export const metadata: Metadata = { title: "Scam trends" };

export default function TrendsPage() {
  return (
    <div className="mx-auto max-w-5xl px-5 pt-12 sm:pt-16">
      <PageIntro title="What scammers are trying right now">
        <p>
          Live counts from checks and confirmed reports on Checkam. We only publish totals, never anyone&apos;s links,
          messages or phone numbers.
        </p>
      </PageIntro>
      <TrendsView />
    </div>
  );
}
