import Image from "next/image";
import Link from "next/link";
import { Checker } from "@/components/Checker";

const LAYERS = [
  {
    name: "Known scam lists",
    body: "Is the link already on a list of confirmed scam sites? That includes Checkam's own Nigerian list, built from reports like yours.",
  },
  {
    name: "Warning signs",
    body: "Fake bank names like 0pay or gtbank-verify, brand-new websites, cheap web addresses, hidden redirects, app downloads.",
  },
  {
    name: "Pattern model",
    body: "A small machine-learning model that has studied what scam links look like, so it can catch ones nobody has reported yet.",
  },
  {
    name: "Scam language",
    body: "In messages: requests for your BVN, PIN or OTP, threats to block your account, fake grants, prizes, loans and jobs.",
  },
];

export default function Home() {
  return (
    <>
      <section className="mx-auto max-w-5xl px-5 pt-12 sm:pt-20">
        <div className="max-w-[46rem]">
          <h1 className="text-[clamp(2.6rem,8.5vw,4.9rem)] font-extrabold">
            Before you click, check am.
          </h1>
          <p className="mt-5 max-w-[38rem] text-lg text-ink-soft sm:text-xl">
            Got a link or message on SMS or WhatsApp that doesn&apos;t feel right? Paste it here. In a few seconds
            Checkam tells you if it&apos;s a scam, and why.
          </p>
          <div className="mt-8">
            <Checker />
          </div>
        </div>
      </section>

      <section className="mx-auto mt-28 max-w-5xl px-5">
        <div className="grid items-center gap-10 md:grid-cols-[1fr_20rem]">
          <div>
            <h2 className="text-[clamp(2rem,5vw,3rem)] font-bold">Put it on your parents&apos; phones</h2>
            <p className="mt-4 max-w-[36rem] text-lg text-ink-soft">
              The people most likely to lose money to a fake bank text are the ones least likely to question it. It
              takes two minutes to set up, and then they can check anything without copying and pasting.
            </p>
            <ol className="mt-8 space-y-5">
              {[
                ["Open Checkam in Chrome on their phone", "Go to this website, the same way you opened it."],
                ["Tap the menu, then “Add to Home screen”", "Checkam now sits on their home screen like an app."],
                ["Show them the share button", "In WhatsApp or SMS, long-press a message, tap Share, and pick Checkam. It checks straight away."],
              ].map(([title, body], i) => (
                <li key={title} className="flex gap-4">
                  <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-ink font-display text-lg font-bold text-white">
                    {i + 1}
                  </span>
                  <span>
                    <span className="block text-lg font-bold">{title}</span>
                    <span className="block text-ink-soft">{body}</span>
                  </span>
                </li>
              ))}
            </ol>
          </div>
          <figure className="mx-auto w-full max-w-[18rem]">
            <Image
              src="/images/placeholder-share-sheet.svg"
              alt="Phone screen showing the share menu with Checkam as an option"
              width={320}
              height={640}
              className="h-auto w-full"
              priority={false}
            />
            <figcaption className="mt-2 text-center text-sm text-ink-soft">Placeholder. Swap in a real screenshot.</figcaption>
          </figure>
        </div>
      </section>

      <section className="mx-auto mt-28 max-w-5xl px-5">
        <h2 className="text-[clamp(2rem,5vw,3rem)] font-bold">What Checkam looks at</h2>
        <p className="mt-4 max-w-[38rem] text-lg text-ink-soft">
          Every check runs four kinds of tests at once, then explains the result in plain English or Pidgin.
        </p>
        <dl className="mt-10 grid gap-x-12 gap-y-8 sm:grid-cols-2">
          {LAYERS.map((l) => (
            <div key={l.name} className="border-t-2 border-ink pt-4">
              <dt className="font-display text-xl font-bold">{l.name}</dt>
              <dd className="mt-2 text-ink-soft">{l.body}</dd>
            </div>
          ))}
        </dl>
        <p className="mt-12 text-lg">
          Got scammed or nearly did?{" "}
          <Link href="/report" className="font-bold text-cobalt underline underline-offset-4">
            Report it
          </Link>{" "}
          and every check after yours gets smarter. Curious what&apos;s going round?{" "}
          <Link href="/trends" className="font-bold text-cobalt underline underline-offset-4">
            See this month&apos;s scam trends
          </Link>
          .
        </p>
      </section>
    </>
  );
}
