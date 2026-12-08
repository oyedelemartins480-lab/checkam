import type { Metadata } from "next";
import { PageIntro } from "@/components/PageIntro";
import { AppealForm } from "./AppealForm";

export const metadata: Metadata = { title: "Site wrongly flagged?" };

export default function AppealPage() {
  return (
    <div className="mx-auto max-w-5xl px-5 pt-12 sm:pt-16">
      <PageIntro title="Is your website wrongly flagged?">
        <p>
          Checkam can make mistakes, especially with new small-business websites. Tell us about your site and we&apos;ll
          review it within 48 hours.
        </p>
      </PageIntro>
      <div className="mt-10 max-w-[40rem]">
        <AppealForm />
      </div>
    </div>
  );
}
