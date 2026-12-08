import type { Metadata } from "next";
import { PageIntro } from "@/components/PageIntro";
import { ReportForm } from "./ReportForm";

export const metadata: Metadata = { title: "Report a scam" };

export default function ReportPage() {
  return (
    <div className="mx-auto max-w-5xl px-5 pt-12 sm:pt-16">
      <PageIntro title="Report a scam">
        <p>
          Got a scam link, message or call? Send it in. A reviewer checks every report, and confirmed scams are blocked
          for everyone who checks after you.
        </p>
      </PageIntro>
      <div className="mt-10 max-w-[40rem]">
        <ReportForm />
      </div>
    </div>
  );
}
