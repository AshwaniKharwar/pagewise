import type { Metadata } from "next";
import Link from "next/link";
import { Fragment } from "react";
import { MarketingIntro } from "@/components/MarketingIntro";
import { Button } from "@/components/ui/button";
import { MarketingNav } from "@/components/MarketingNav";
import { MarketingFooter } from "@/components/MarketingFooter";
import { SITE_DOCUMENTATION, SUPPORT_EMAIL, WIDGET_EMBED_REFERENCE } from "@/lib/docs/siteDocumentation";
import { WIDGET_EMBED_EXAMPLE } from "@/lib/site-assistant";

export const metadata: Metadata = {
  title: "Documentation",
  description:
    "Pagewise documentation: setup, usage, features, pricing plans, widget embed, FAQ, and support contact.",
};

export default function DocsPage() {
  return (
    <div className="relative min-h-screen overflow-x-hidden bg-background text-foreground">
      <MarketingNav />

      <MarketingIntro
        label="Documentation"
        title="Pagewise Docs"
        description="Everything about Pagewise — setup, usage, features, how it works, and support."
        readingWidth
      >
        <div className="mt-6 flex flex-wrap gap-3">
          <Button asChild variant="outline"><a href={`mailto:${SUPPORT_EMAIL}`}>Contact support</a></Button>
          <Button asChild><Link href="/signup">Start creating</Link></Button>
        </div>
      </MarketingIntro>

      <div className="mx-auto max-w-[980px] px-5 py-10 sm:px-8 lg:px-10 lg:py-14">
        <nav
          aria-label="Documentation sections"
          className="mb-12 rounded-[24px] border border-border bg-card p-6"
        >
          <p className="mb-3 font-mono text-xs tracking-wider text-muted-foreground uppercase">
            On this page
          </p>
          <ul className="grid gap-2 sm:grid-cols-2">
            {SITE_DOCUMENTATION.map((section) => (
              <li key={section.id}>
                <a
                  href={`#${section.id}`}
                  className="text-sm text-muted-foreground underline-offset-4 transition hover:text-brand hover:underline"
                >
                  {section.title}
                </a>
              </li>
            ))}
          </ul>
        </nav>

        <article className="space-y-14">
          {SITE_DOCUMENTATION.map((section) => (
            <section
              key={section.id}
              id={section.id}
              className="scroll-mt-28 border-b border-foreground/10 pb-14 last:border-b-0"
            >
              <h2 className="mb-4 font-display text-3xl tracking-tight sm:text-4xl">
                {section.title}
              </h2>
              <div className="space-y-4 text-base leading-relaxed text-muted-foreground">
                {section.body.split("\n\n").map((paragraph, index) => {
                  const text = paragraph.trim();
                  if (text === WIDGET_EMBED_REFERENCE) {
                    return (
                      <figure key={index} className="rounded-lg border border-border bg-card p-4">
                        <figcaption className="mb-2 text-sm font-medium">Example embed script</figcaption>
                        <pre className="overflow-x-auto text-sm"><code>{WIDGET_EMBED_EXAMPLE}</code></pre>
                      </figure>
                    );
                  }
                  return (
                    <p key={index} className="whitespace-pre-line">
                      {text.split(SUPPORT_EMAIL).map((part, partIndex) => (
                        <Fragment key={partIndex}>
                          {partIndex > 0 && (
                            <a className="underline underline-offset-4" href={`mailto:${SUPPORT_EMAIL}`}>
                              Pagewise support
                            </a>
                          )}
                          {part}
                        </Fragment>
                      ))}
                    </p>
                  );
                })}
              </div>
            </section>
          ))}
        </article>

        <div className="mt-16 border border-foreground/10 bg-secondary/40 p-6">
          <h2 className="font-display text-2xl tracking-tight">Need help?</h2>
          <p className="mt-2 text-sm text-muted-foreground">
            Email{" "}
            <a
              href={`mailto:${SUPPORT_EMAIL}`}
              className="font-medium text-foreground underline underline-offset-4"
            >
              Pagewise support
            </a>
            . We typically respond within 24 to 48 hours on business days.
          </p>
        </div>
      </div>

      <MarketingFooter />
    </div>
  );
}
