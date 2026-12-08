"use client";
import { useEffect } from "react";

// Registers the service worker so Checkam can be installed ("Add to Home screen")
// and appear in Android's share menu.
export function SWRegister() {
  useEffect(() => {
    if ("serviceWorker" in navigator && process.env.NODE_ENV === "production") {
      navigator.serviceWorker.register("/sw.js").catch(() => {});
    }
  }, []);
  return null;
}
