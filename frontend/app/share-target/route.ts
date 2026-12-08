import { NextResponse } from "next/server";

// Receives content from Android's share menu (see app/manifest.ts), hands it to the home page
// in a short-lived cookie (never in the URL), and redirects there to run the check.
export async function POST(request: Request) {
  let shared = "";
  try {
    const form = await request.formData();
    const parts = ["title", "text", "url"]
      .map((k) => form.get(k))
      .filter((v): v is string => typeof v === "string" && v.trim().length > 0);
    shared = Array.from(new Set(parts)).join(" ").slice(0, 3000);
  } catch {
    // fall through with nothing shared
  }
  const res = NextResponse.redirect(new URL("/", request.url), 303);
  if (shared) {
    res.cookies.set("checkam_shared", encodeURIComponent(shared), {
      maxAge: 120,
      path: "/",
      sameSite: "lax",
      secure: process.env.NODE_ENV === "production",
    });
  }
  return res;
}

export function GET(request: Request) {
  return NextResponse.redirect(new URL("/", request.url));
}
