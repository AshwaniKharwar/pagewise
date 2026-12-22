"use client";

import * as Sentry from "@sentry/browser";
import { useEffect } from "react";

export default function GlobalError({
  error,
  reset,
}: {
  error: Error & { digest?: string };
  reset: () => void;
}) {
  useEffect(() => {
    Sentry.captureException(error);
  }, [error]);

  return (
    <html lang="en">
      <body>
        <style>{`
          body { margin: 0; color-scheme: light dark; font-family: system-ui, sans-serif; }
          main { min-height: 100svh; display: grid; place-items: center; background: light-dark(#fcfcff, #121321); padding: 20px; box-sizing: border-box; }
          .recovery { max-width: 32rem; padding: clamp(24px, 6vw, 48px); border: 1px solid light-dark(#dce0ec, #3a405a); border-radius: 30px; background: light-dark(#f2f4fe, #1a1d34); color: light-dark(#171922, #f5f6fc); text-align: center; }
          .recovery h1 { margin: 0; font-size: clamp(1.75rem, 5vw, 2.25rem); letter-spacing: -0.04em; }
          .recovery p { color: light-dark(#5e6275, #b3b8d1); }
          .recovery button { cursor: pointer; border: 0; border-radius: 999px; padding: 10px 20px; background: light-dark(#171922, #e9edff); color: light-dark(#fff, #151829); font: inherit; font-weight: 650; }
        `}</style>
        <main>
          <div className="recovery">
            <h1>Something went wrong</h1>
            <p>Try reloading this part of BotWebAI.</p>
            <button type="button" onClick={reset}>Try again</button>
          </div>
        </main>
      </body>
    </html>
  );
}
