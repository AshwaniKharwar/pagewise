"use client";

import { usePathname } from "next/navigation";
import Script from "next/script";

export function WidgetScript() {
  const pathname = usePathname();

  // Hide the widget on /dashboard and any nested routes like /dashboard/example
  const isDashboard =
    pathname === "/dashboard" ||
    pathname.startsWith("/dashboard/") ||
    pathname.startsWith("/bot/");

  const key = process.env.NEXT_PUBLIC_WIDGET_KEY;
  if (!key) return null;

  return (
    <>
      {isDashboard && (
        <style>{`
          #ttw-widget-host {
            display: none !important;
          }
        `}</style>
      )}
      {!isDashboard && (
        <Script
          src="/api/widget/widget.js"
          data-bot="bot-web-ai"
          data-api-key={key}
        />
      )}
    </>
  );
}
